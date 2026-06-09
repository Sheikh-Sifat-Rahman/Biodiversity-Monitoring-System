"""
Generate the Wildlife Tracker project report PDF.
Run: python generate_project_report.py
"""

from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUTPUT_PATH = Path(__file__).parent / "Wildlife_Tracker_Project_Report.pdf"

FOREST_DARK = colors.HexColor("#14532d")
FOREST_MID = colors.HexColor("#166534")
FOREST_LIGHT = colors.HexColor("#4ade80")
ACCENT = colors.HexColor("#052e16")
MUTED = colors.HexColor("#6b7280")
TABLE_HEADER = colors.HexColor("#dcfce7")
TABLE_ALT = colors.HexColor("#f0fdf4")


def build_styles():
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=28,
            leading=34,
            textColor=FOREST_DARK,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=14,
            leading=18,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "heading1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=FOREST_DARK,
            spaceBefore=18,
            spaceAfter=10,
            borderPadding=0,
        ),
        "heading2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=FOREST_MID,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            textColor=ACCENT,
            alignment=TA_JUSTIFY,
            spaceAfter=8,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=14,
            textColor=ACCENT,
            leftIndent=14,
            bulletIndent=0,
            spaceAfter=4,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9,
            leading=12,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "footer": ParagraphStyle(
            "Footer",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }
    return styles


def hr():
    return HRFlowable(width="100%", thickness=1, color=FOREST_LIGHT, spaceBefore=6, spaceAfter=10)


def make_table(data, col_widths=None):
    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER),
                ("TEXTCOLOR", (0, 0), (-1, 0), FOREST_DARK),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbf7d0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, TABLE_ALT]),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "Wildlife Tracker — Project Report")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_report():
    styles = build_styles()
    story = []

    # ── Cover page ──────────────────────────────────────────────
    story.append(Spacer(1, 3.5 * cm))
    story.append(Paragraph("Wildlife Tracker", styles["title"]))
    story.append(Paragraph("Local AI-Powered Wildlife Detection Web Application", styles["subtitle"]))
    story.append(Spacer(1, 0.8 * cm))
    story.append(hr())

    cover_meta = [
        ["Document Type", "Technical Project Report"],
        ["Project Version", "3.0.0"],
        ["Report Date", date.today().strftime("%B %d, %Y")],
        ["Architecture", "FastAPI Backend + React Frontend"],
        ["ML Pipeline", "YOLOv8-Large + Florence-2-Large (Two-Stage)"],
        ["Deployment", "Local / On-Premises (No Cloud Dependency)"],
    ]
    story.append(make_table([["Field", "Detail"], *cover_meta], col_widths=[5.5 * cm, 10.5 * cm]))
    story.append(Spacer(1, 1.2 * cm))
    story.append(
        Paragraph(
            "A decoupled full-stack application for real-time and static wildlife species "
            "identification, optimized for consumer hardware (16 GB RAM, 8 GB VRAM GPU).",
            styles["caption"],
        )
    )
    story.append(PageBreak())

    # ── 1. Executive Summary ────────────────────────────────────
    story.append(Paragraph("1. Executive Summary", styles["heading1"]))
    story.append(
        Paragraph(
            "Wildlife Tracker is a locally hosted computer vision web application designed to detect, "
            "classify, and log wildlife sightings from static images and live PC webcam feeds. "
            "Unlike cloud-dependent solutions, every stage of machine learning inference runs entirely "
            "on the user's machine, ensuring data privacy, offline capability, and zero recurring API costs.",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "The system employs a two-stage vision pipeline: Stage 1 uses YOLOv8-Large for fast, "
            "accurate bounding-box detection of general animal categories; Stage 2 passes cropped "
            "detection regions to Microsoft's Florence-2-large vision-language model via Visual "
            "Question Answering (VQA) to resolve exact species names such as <i>Barn Swallow</i> "
            "or <i>American Black Bear</i>.",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "<b>Key outcomes:</b> Three operational modes (static upload, live webcam, sighting history), "
            "GPU-accelerated inference with CPU fallback, SQLite-backed persistence with intelligent "
            "debounce logging, and a modern React dashboard with real-time bounding-box overlays.",
            styles["body"],
        )
    )

    # ── 2. Introduction ─────────────────────────────────────────
    story.append(Paragraph("2. Introduction", styles["heading1"]))
    story.append(Paragraph("2.1 Background", styles["heading2"]))
    story.append(
        Paragraph(
            "Wildlife monitoring is essential for ecological research, conservation planning, and "
            "citizen science initiatives. Traditional field surveys are labour-intensive and "
            "intermittent. Automated computer vision systems can provide continuous, scalable "
            "observation — but most commercial solutions route imagery to remote cloud APIs, "
            "raising concerns about latency, connectivity, cost, and data sovereignty.",
            styles["body"],
        )
    )
    story.append(Paragraph("2.2 Problem Statement", styles["heading2"]))
    story.append(
        Paragraph(
            "There is a need for a self-contained wildlife tracking tool that: (a) operates without "
            "internet connectivity after initial model download; (b) achieves species-level "
            "classification beyond generic labels; (c) provides both batch image analysis and "
            "real-time webcam monitoring; and (d) maintains a searchable historical log of sightings.",
            styles["body"],
        )
    )
    story.append(Paragraph("2.3 Project Scope", styles["heading2"]))
    for item in [
        "Static image upload with drag-and-drop interface and canvas overlay visualisation.",
        "Live PC webcam streaming with WebSocket-based real-time inference.",
        "Historical sighting dashboard with expandable species detail cards.",
        "Local SQLite database for persistent wildlife encounter records.",
        "Two-stage ML pipeline optimised for 16 GB RAM and 8 GB VRAM hardware.",
    ]:
        story.append(Paragraph(f"• {item}", styles["bullet"]))

    # ── 3. System Architecture ─────────────────────────────────
    story.append(Paragraph("3. System Architecture", styles["heading1"]))
    story.append(
        Paragraph(
            "The application follows a strict decoupled architecture with a Python FastAPI backend "
            "and a React single-page frontend, communicating via HTTP REST and WebSocket protocols.",
            styles["body"],
        )
    )

    arch_data = [
        ["Layer", "Technology", "Responsibility"],
        ["Frontend", "React 18 + Vite + Tailwind CSS", "UI, canvas rendering, webcam capture, API calls"],
        ["API Gateway", "FastAPI + Uvicorn", "REST endpoints, WebSocket stream, CORS, file storage"],
        ["Inference Engine", "YOLOv8-L + Florence-2-large", "Detection, cropping, species classification"],
        ["Database", "SQLite + SQLAlchemy (async)", "Sighting logs, schema migration"],
        ["Storage", "Local filesystem (/storage)", "Persisted detection images"],
    ]
    story.append(make_table(arch_data, col_widths=[3.2 * cm, 5.3 * cm, 7.5 * cm]))

    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("3.1 Data Flow", styles["heading2"]))
    flow_steps = [
        "<b>Static Image Mode:</b> User uploads image → FastAPI saves to /storage → InferenceEngine "
        "runs two-stage pipeline → Results returned as JSON with bounding boxes → High-confidence "
        "detections logged to SQLite.",
        "<b>Live Webcam Mode:</b> Browser captures JPEG frames → WebSocket sends binary payload → "
        "Backend processes one frame at a time → Detection JSON returned → Canvas overlay updated → "
        "Next frame dispatched only after response (zero queue buildup).",
        "<b>History Mode:</b> Frontend fetches GET /api/logs → Expandable card grid displays "
        "species name, generic type, confidence, timestamp, and captured image.",
    ]
    for step in flow_steps:
        story.append(Paragraph(f"• {step}", styles["bullet"]))

    story.append(PageBreak())

    # ── 4. Machine Learning Pipeline ────────────────────────────
    story.append(Paragraph("4. Machine Learning Pipeline", styles["heading1"]))
    story.append(Paragraph("4.1 Stage 1 — Object Detection (YOLOv8-Large)", styles["heading2"]))
    story.append(
        Paragraph(
            "YOLOv8-Large (<i>yolov8l.pt</i>) serves as the primary detector. It is loaded via "
            "Ultralytics and explicitly mapped to the CUDA GPU device when available, with automatic "
            "CPU fallback. The model identifies bounding boxes for ten COCO wildlife classes: "
            "bird, cat, dog, horse, sheep, cow, elephant, bear, zebra, and giraffe. "
            "Detections below 25% confidence are discarded at inference time.",
            styles["body"],
        )
    )
    story.append(Paragraph("4.2 Stage 2 — Species Classification (Florence-2-Large)", styles["heading2"]))
    story.append(
        Paragraph(
            "For each detected bounding box, the image region is programmatically cropped and passed "
            "to <i>microsoft/Florence-2-large</i>, a 0.77B-parameter vision-language model from "
            "Microsoft. A tailored Visual Question Answering (VQA) prompt is sent per generic class "
            "(e.g., <i>\"What is the exact bird species shown in this image?\"</i>). The model's "
            "response is parsed and cleaned to produce a specific species name. A combined confidence "
            "score is computed as a weighted blend of detection confidence (55%) and classification "
            "confidence (45%).",
            styles["body"],
        )
    )

    ml_specs = [
        ["Component", "Model / Library", "VRAM (approx.)", "Device"],
        ["Detector", "YOLOv8-Large (yolov8l.pt)", "~1–2 GB", "CUDA / CPU"],
        ["Classifier", "Florence-2-large", "~3–4 GB (fp16)", "CUDA / CPU"],
        ["Framework", "PyTorch + Ultralytics + Transformers 4.46.3", "—", "—"],
        ["Total Footprint", "Both models loaded simultaneously", "~5–6 GB VRAM", "8 GB GPU ready"],
    ]
    story.append(make_table(ml_specs, col_widths=[3.5 * cm, 5.5 * cm, 3.5 * cm, 3.5 * cm]))

    story.append(Paragraph("4.3 Detection Output Schema", styles["heading2"]))
    story.append(
        Paragraph(
            "Each inference result returns a structured JSON payload per detection:",
            styles["body"],
        )
    )
    schema_data = [
        ["Field", "Type", "Example"],
        ["box", "float[4] (normalised)", "[0.12, 0.34, 0.56, 0.78]"],
        ["generic_label", "string", "bird"],
        ["generic_type", "string", "Bird"],
        ["specific_species", "string", "Barn Swallow"],
        ["confidence", "float", "0.89"],
        ["detection_confidence", "float", "0.92"],
        ["classification_confidence", "float", "0.85"],
    ]
    story.append(make_table(schema_data, col_widths=[4.5 * cm, 4.5 * cm, 7 * cm]))

    # ── 5. Backend Design ───────────────────────────────────────
    story.append(Paragraph("5. Backend Design", styles["heading1"]))
    story.append(Paragraph("5.1 API Endpoints", styles["heading2"]))
    api_data = [
        ["Method", "Endpoint", "Description"],
        ["GET", "/api/health", "Service health check and inference device info"],
        ["POST", "/api/upload", "Upload image, run pipeline, log if confidence > 75%"],
        ["GET", "/api/logs", "Chronological list of all wildlife sighting records"],
        ["GET", "/api/images/{filename}", "Serve a stored detection image file"],
        ["WebSocket", "/api/stream", "Real-time binary frame inference from webcam"],
    ]
    story.append(make_table(api_data, col_widths=[2.5 * cm, 5 * cm, 8.5 * cm]))

    story.append(Paragraph("5.2 Database Schema", styles["heading2"]))
    story.append(
        Paragraph(
            "Wildlife sightings are persisted in a SQLite database via asynchronous SQLAlchemy. "
            "The <i>wildlife_logs</i> table stores the following fields:",
            styles["body"],
        )
    )
    db_data = [
        ["Column", "Type", "Description"],
        ["id", "Integer (PK)", "Auto-incrementing unique identifier"],
        ["generic_type", "String(64)", "Broad animal category (Bird, Mammal)"],
        ["specific_species", "String(128)", "Resolved species name (e.g., Barn Swallow)"],
        ["confidence_score", "Float", "Combined detection + classification confidence"],
        ["timestamp", "DateTime (UTC)", "Time of sighting, indexed for chronological queries"],
        ["image_path", "String(512)", "Local path to saved detection image"],
    ]
    story.append(make_table(db_data, col_widths=[3.5 * cm, 3.5 * cm, 9 * cm]))

    story.append(Paragraph("5.3 Performance Optimisations", styles["heading2"]))
    for item in [
        "<b>15-Second Debounce:</b> Duplicate log entries for the same species within a 15-second "
        "window are suppressed to prevent database flooding during continuous webcam monitoring.",
        "<b>Singleton Inference Engine:</b> Both ML models are loaded once at application startup "
        "and reused across all requests, eliminating per-request model loading overhead.",
        "<b>Async Thread Offloading:</b> CPU/GPU-bound inference runs via asyncio.to_thread() to "
        "prevent blocking the FastAPI event loop and WebSocket connections.",
        "<b>GPU Memory Management:</b> torch.cuda.empty_cache() is called after each Florence-2 "
        "classification pass to prevent VRAM fragmentation on 8 GB GPUs.",
        "<b>Schema Migration:</b> Automatic SQLite ALTER TABLE and table-rebuild logic handles "
        "upgrades from legacy database schemas without data loss.",
    ]:
        story.append(Paragraph(f"• {item}", styles["bullet"]))

    story.append(PageBreak())

    # ── 6. Frontend Design ──────────────────────────────────────
    story.append(Paragraph("6. Frontend Design", styles["heading1"]))
    story.append(
        Paragraph(
            "The frontend is a React 18 single-page application built with Vite and styled using "
            "Tailwind CSS. A forest-green colour palette reinforces the wildlife theme. The "
            "application is organised into three tabbed views managed by App.jsx.",
            styles["body"],
        )
    )

    fe_data = [
        ["Component", "File", "Functionality"],
        ["ImageUploader", "ImageUploader.jsx", "Drag-and-drop upload, canvas bounding-box overlay, findings list"],
        ["LiveCamera", "LiveCamera.jsx", "Webcam access, WebSocket streaming, sequential frame dispatch, latency display"],
        ["LogHistory", "LogHistory.jsx", "Expandable sighting card grid, summary statistics, refresh control"],
        ["Detection Utils", "detectionRender.js", "Shared label formatting: \"Species Name (89%)\", colour hashing, box drawing"],
    ]
    story.append(make_table(fe_data, col_widths=[3 * cm, 4.5 * cm, 8.5 * cm]))

    story.append(Paragraph("6.1 Live Camera Frame Throttling", styles["heading2"]))
    story.append(
        Paragraph(
            "Because the two-stage pipeline is computationally heavy, the LiveCamera component "
            "implements a request-response frame dispatch algorithm. A new JPEG frame is captured "
            "and sent over the WebSocket only after the backend returns a detection payload for "
            "the previous frame. This ensures zero message queue buildup, prevents UI freezing, "
            "and displays real-time inference latency in milliseconds.",
            styles["body"],
        )
    )

    # ── 7. Technology Stack ───────────────────────────────────────
    story.append(Paragraph("7. Technology Stack", styles["heading1"]))
    tech_data = [
        ["Category", "Technology", "Version / Notes"],
        ["Backend Framework", "FastAPI", "0.109+"],
        ["ASGI Server", "Uvicorn", "0.27+ with WebSocket support"],
        ["ML — Detection", "Ultralytics YOLOv8-Large", "yolov8l.pt"],
        ["ML — Classification", "Microsoft Florence-2-large", "Hugging Face Transformers 4.46.3"],
        ["ML — Runtime", "PyTorch + torchvision", "2.1+ with CUDA support"],
        ["ML — Backbones", "timm, einops, accelerate", "Vision transformer dependencies"],
        ["Database", "SQLite + SQLAlchemy (async) + aiosqlite", "Local async persistence"],
        ["Frontend", "React + Vite", "React 18, Vite 5"],
        ["Styling", "Tailwind CSS", "Utility-first responsive design"],
        ["Communication", "HTTP REST + WebSocket", "Proxied via Vite dev server"],
    ]
    story.append(make_table(tech_data, col_widths=[3.5 * cm, 5 * cm, 7.5 * cm]))

    # ── 8. Project Structure ─────────────────────────────────────
    story.append(Paragraph("8. Project Directory Structure", styles["heading1"]))
    structure_text = (
        "<font face='Courier' size='9'>"
        "ESL PROJECT ON VS CODE/<br/>"
        "├── backend/<br/>"
        "│   ├── main.py          # FastAPI gateway (REST + WebSocket)<br/>"
        "│   ├── inference.py     # Two-stage InferenceEngine singleton<br/>"
        "│   ├── models.py        # WildlifeLog SQLAlchemy model<br/>"
        "│   ├── database.py      # Async SQLite engine + migration<br/>"
        "│   ├── requirements.txt # Python dependencies<br/>"
        "│   └── storage/         # Saved detection images<br/>"
        "├── frontend/<br/>"
        "│   ├── src/<br/>"
        "│   │   ├── App.jsx                    # Tabbed dashboard<br/>"
        "│   │   ├── components/<br/>"
        "│   │   │   ├── ImageUploader.jsx      # Static image mode<br/>"
        "│   │   │   ├── LiveCamera.jsx         # Webcam streaming<br/>"
        "│   │   │   └── LogHistory.jsx         # Sighting dashboard<br/>"
        "│   │   └── utils/detectionRender.js   # Shared canvas utilities<br/>"
        "│   ├── vite.config.js  # Dev server + API proxy<br/>"
        "│   └── package.json<br/>"
        "└── README.md"
        "</font>"
    )
    story.append(Paragraph(structure_text, styles["body"]))

    story.append(PageBreak())

    # ── 9. Installation & Usage ─────────────────────────────────
    story.append(Paragraph("9. Installation and Usage", styles["heading1"]))
    story.append(Paragraph("9.1 Prerequisites", styles["heading2"]))
    for item in [
        "Python 3.10 or higher",
        "Node.js 18 or higher",
        "NVIDIA GPU with CUDA support (recommended; CPU fallback available)",
        "16 GB system RAM, 8 GB VRAM GPU (recommended hardware profile)",
        "PC webcam (for Live Camera mode)",
    ]:
        story.append(Paragraph(f"• {item}", styles["bullet"]))

    story.append(Paragraph("9.2 Backend Setup", styles["heading2"]))
    backend_steps = [
        "Navigate to the backend/ directory and create a Python virtual environment.",
        "Activate the virtual environment and install dependencies: pip install -r requirements.txt",
        "Start the API server: uvicorn main:app --reload --host 127.0.0.1 --port 8000",
        "On first launch, YOLOv8-L (~90 MB) and Florence-2-large (~1.5 GB) weights download automatically.",
    ]
    for i, step in enumerate(backend_steps, 1):
        story.append(Paragraph(f"{i}. {step}", styles["bullet"]))

    story.append(Paragraph("9.3 Frontend Setup", styles["heading2"]))
    frontend_steps = [
        "Navigate to the frontend/ directory and run: npm install",
        "Start the development server: npm run dev",
        "Open http://localhost:5173 in a web browser.",
        "Allow camera permissions when prompted (Live Camera tab).",
    ]
    for i, step in enumerate(frontend_steps, 1):
        story.append(Paragraph(f"{i}. {step}", styles["bullet"]))

    # ── 10. Challenges & Solutions ──────────────────────────────
    story.append(Paragraph("10. Challenges and Solutions", styles["heading1"]))
    challenges = [
        [
            "Transformers v5 incompatibility with Florence-2 remote config code "
            "(AttributeError: forced_bos_token_id)",
            "Pinned transformers==4.46.3 and huggingface-hub&lt;1.0; used AutoProcessor with "
            "trust_remote_code=True for stable model loading.",
        ],
        [
            "Heavy model causing WebSocket frame queue buildup and UI lag",
            "Implemented request-response frame throttling: only one frame in flight at a time; "
            "next frame sent after backend response.",
        ],
        [
            "Duplicate database entries during continuous webcam monitoring",
            "Added 15-second species debounce mechanism with asyncio lock for thread-safe deduplication.",
        ],
        [
            "Legacy database schema migration without data loss",
            "Automatic ALTER TABLE for new columns, legacy data copy, and full table rebuild when "
            "old and new schemas coexist.",
        ],
        [
            "8 GB VRAM constraint with two large models loaded simultaneously",
            "Florence-2 loaded in float16 on CUDA; torch.cuda.empty_cache() after each classification; "
            "frame downscaling to 640px width before WebSocket transmission.",
        ],
    ]
    ch_data = [["Challenge", "Solution"], *challenges]
    story.append(make_table(ch_data, col_widths=[6.5 * cm, 10 * cm]))

    # ── 11. Future Enhancements ──────────────────────────────────
    story.append(Paragraph("11. Future Enhancements", styles["heading1"]))
    for item in [
        "Fine-tune Florence-2 or integrate BioCLIP on iNaturalist dataset for domain-specific accuracy.",
        "Add geographic GPS tagging and interactive map visualisation of sighting locations.",
        "Implement model quantization (INT8) for faster inference on edge devices.",
        "Export sighting reports as CSV/PDF and support batch folder processing.",
        "Add user authentication and multi-user sighting journals.",
        "Deploy via Docker Compose for one-command setup across platforms.",
    ]:
        story.append(Paragraph(f"• {item}", styles["bullet"]))

    # ── 12. Conclusion ────────────────────────────────────────────
    story.append(Paragraph("12. Conclusion", styles["heading1"]))
    story.append(
        Paragraph(
            "Wildlife Tracker demonstrates that production-quality, species-level wildlife identification "
            "can be achieved entirely on local hardware without cloud dependencies. By combining "
            "YOLOv8-Large's robust object detection with Florence-2-large's vision-language "
            "understanding, the system bridges the gap between generic animal detection and "
            "meaningful species identification.",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "The decoupled FastAPI + React architecture ensures maintainability and extensibility, "
            "while performance optimisations — GPU acceleration, frame throttling, debounce logging, "
            "and async inference offloading — make the application practical for real-world deployment "
            "on consumer-grade PCs with 16 GB RAM and 8 GB VRAM GPUs.",
            styles["body"],
        )
    )
    story.append(Spacer(1, 1 * cm))
    story.append(hr())
    story.append(
        Paragraph(
            f"<i>Report generated on {date.today().strftime('%B %d, %Y')} — Wildlife Tracker v3.0.0</i>",
            styles["caption"],
        )
    )

    doc = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Wildlife Tracker — Project Report",
        author="Wildlife Tracker Development Team",
    )
    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    return OUTPUT_PATH


if __name__ == "__main__":
    path = build_report()
    print(f"Report generated: {path}")
