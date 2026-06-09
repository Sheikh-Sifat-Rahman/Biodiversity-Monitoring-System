import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

from fastapi import Depends, FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import async_session_factory, get_session, init_db
from inference import get_inference_engine
from models import WildlifeLog

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STORAGE_DIR = Path(__file__).parent / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

CONFIDENCE_LOG_THRESHOLD = 0.75
DEBOUNCE_SECONDS = 15

recent_species_log: dict[str, datetime] = {}
recent_species_lock = asyncio.Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    engine = get_inference_engine()
    logger.info("Inference device: %s", engine.device_info)
    logger.info("Wildlife Tracker API started.")
    yield
    logger.info("Wildlife Tracker API shutting down.")


app = FastAPI(
    title="Wildlife Tracker API",
    description="Local wildlife detection with YOLOv8-L + Florence-2-large pipeline",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def should_log_species(species_name: str) -> bool:
    now = datetime.now(timezone.utc)

    async with recent_species_lock:
        last_logged = recent_species_log.get(species_name)

        if last_logged is not None:
            elapsed = (now - last_logged).total_seconds()
            if elapsed < DEBOUNCE_SECONDS:
                return False

        recent_species_log[species_name] = now
        return True


async def log_detection(
    generic_type: str,
    specific_species: str,
    confidence_score: float,
    image_path: str,
) -> WildlifeLog | None:
    if confidence_score <= CONFIDENCE_LOG_THRESHOLD:
        return None

    if not await should_log_species(specific_species):
        logger.info(
            "Skipping duplicate log for '%s' within %ds debounce window.",
            specific_species,
            DEBOUNCE_SECONDS,
        )
        return None

    async with async_session_factory() as session:
        log_entry = WildlifeLog(
            generic_type=generic_type,
            specific_species=specific_species,
            confidence_score=confidence_score,
            image_path=image_path,
            timestamp=datetime.now(timezone.utc),
        )
        session.add(log_entry)
        await session.commit()
        await session.refresh(log_entry)
        logger.info(
            "Logged detection: %s (%s) confidence=%.2f",
            specific_species,
            generic_type,
            confidence_score,
        )
        return log_entry


def serialize_log_entry(log: WildlifeLog) -> dict:
    image_filename = image_path_filename(log.image_path)
    return {
        "id": log.id,
        "generic_type": log.generic_type,
        "specific_species": log.specific_species,
        "confidence_score": log.confidence_score,
        "timestamp": log.timestamp.isoformat(),
        "image_path": log.image_path,
        "image_url": (
            f"/api/images/{image_filename}"
            if log.image_path != "webcam_stream"
            else None
        ),
    }


def image_path_filename(image_path: str) -> str:
    if "\\" in image_path:
        return PureWindowsPath(image_path).name
    return Path(image_path).name


@app.get("/api/health")
async def health_check():
    engine = get_inference_engine()
    return {
        "status": "ok",
        "service": "wildlife-tracker",
        "version": "3.0.0",
        "inference": engine.device_info,
    }


@app.post("/api/upload")
async def upload_image(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        return {"error": "Uploaded file must be an image.", "detections": []}

    image_bytes = await file.read()
    if not image_bytes:
        return {"error": "Empty file received.", "detections": []}

    file_extension = Path(file.filename or "upload.jpg").suffix or ".jpg"
    saved_filename = f"{uuid.uuid4().hex}{file_extension}"
    saved_path = STORAGE_DIR / saved_filename

    with open(saved_path, "wb") as image_file:
        image_file.write(image_bytes)

    try:
        engine = get_inference_engine()
        detections = await engine.predict_and_enrich(image_bytes, animals_only=True)
    except Exception as exc:
        logger.exception("Image upload inference failed: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": f"Inference failed: {exc}",
                "detections": [],
                "logged": [],
            },
        )

    logged_entries: list[dict] = []

    for detection in detections:
        try:
            log_entry = await log_detection(
                generic_type=detection["generic_type"],
                specific_species=detection["specific_species"],
                confidence_score=detection["confidence"],
                image_path=str(saved_path),
            )
        except Exception as exc:
            logger.exception("Failed to log detection: %s", exc)
            continue
        if log_entry is not None:
            logged_entries.append(serialize_log_entry(log_entry))

    inference_engine = get_inference_engine()
    return {
        "filename": saved_filename,
        "image_url": f"/api/images/{saved_filename}",
        "detections": detections,
        "logged": logged_entries,
        "inference": inference_engine.device_info,
    }


@app.get("/api/images/{filename}")
async def get_image(filename: str):
    from fastapi import HTTPException
    from fastapi.responses import FileResponse

    image_path = STORAGE_DIR / filename
    if not image_path.exists() or not image_path.is_file():
        raise HTTPException(status_code=404, detail="Image not found.")

    return FileResponse(image_path)


@app.get("/api/logs")
async def get_logs(session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(WildlifeLog).order_by(WildlifeLog.timestamp.desc())
    )
    logs = result.scalars().all()

    return {
        "logs": [serialize_log_entry(log) for log in logs]
    }


@app.websocket("/api/stream")
async def websocket_stream(websocket: WebSocket):
    await websocket.accept()
    engine = get_inference_engine()
    processing_lock = asyncio.Lock()

    logger.info(
        "WebSocket client connected — dual-stage inference on device '%s'.",
        engine.device,
    )

    try:
        while True:
            frame_bytes = await websocket.receive_bytes()

            async with processing_lock:
                try:
                    detections = await engine.predict_and_enrich(
                        frame_bytes,
                        animals_only=True,
                    )

                    for detection in detections:
                        await log_detection(
                            generic_type=detection["generic_type"],
                            specific_species=detection["specific_species"],
                            confidence_score=detection["confidence"],
                            image_path="webcam_stream",
                        )

                    await websocket.send_json({"detections": detections})

                except Exception as exc:
                    logger.exception("WebSocket inference error: %s", exc)
                    await websocket.send_json(
                        {"detections": [], "error": str(exc)}
                    )

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected.")
    except Exception as exc:
        logger.exception("WebSocket error: %s", exc)
