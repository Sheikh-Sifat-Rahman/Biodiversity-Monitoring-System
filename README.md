# Wildlife Tracker

A local, high-performance wildlife detection web application. Upload static images or stream from your PC webcam to run real-time species identification using a two-stage YOLOv8-L + Florence-2-large pipeline with CUDA GPU acceleration — all inference happens on your machine.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  React Frontend (Vite + Tailwind)                       │
│  ├── ImageUploader   → POST /api/upload                 │
│  ├── LiveCamera      → WebSocket /api/stream            │
│  └── LogHistory      → GET /api/logs                    │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP REST + WebSocket
┌──────────────────────▼──────────────────────────────────┐
│  FastAPI Backend                                        │
│  ├── InferenceEngine (YOLOv8-L + Florence-2-large)      │
│  ├── SQLite persistence (async SQLAlchemy)              │
│  └── 15s species debounce for duplicate log suppression   │
└─────────────────────────────────────────────────────────┘
```

## Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- A webcam (for Live PC Camera mode)

## Setup

### Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

On first launch, model weights are downloaded automatically:
- YOLOv8 Large (`yolov8l.pt`, ~90 MB)
- Florence-2-large (`microsoft/Florence-2-large`, ~1.5 GB)

CUDA GPU acceleration is used when available. Optimized for 16 GB RAM + 8 GB VRAM systems.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

## API Endpoints

| Method    | Path              | Description                                      |
|-----------|-------------------|--------------------------------------------------|
| `GET`     | `/api/health`     | Health check                                     |
| `POST`    | `/api/upload`     | Upload image, run detection, log if conf > 75%   |
| `GET`     | `/api/logs`       | Chronological list of all logged sightings       |
| `GET`     | `/api/images/{filename}` | Serve a stored detection image          |
| `WebSocket` | `/api/stream`   | Real-time frame inference from webcam feed       |

## Detected Animal Classes

YOLOv8 (COCO-trained) detects these wildlife species:

`bird`, `cat`, `dog`, `horse`, `sheep`, `cow`, `elephant`, `bear`, `zebra`, `giraffe`

## Key Features

- **Two-Stage Pipeline** — YOLOv8-L detection + Florence-2-large VQA for exact species identification
- **GPU Acceleration** — Automatic CUDA routing when `torch.cuda.is_available()`
- **Static Image Mode** — Drag-and-drop upload with bounding box overlay on canvas
- **Live Webcam Mode** — Request-response WebSocket pipeline (one frame in flight at a time)
- **Sighting Dashboard** — Expandable card grid with scientific names and species descriptions
- **Debounce Logging** — Same species detected within 15 seconds won't create duplicate DB entries
- **Local-Only** — No cloud APIs; all ML inference runs on your hardware

## Project Structure

```
├── backend/
│   ├── database.py      # Async SQLite engine & session factory
│   ├── models.py        # WildlifeLog SQLAlchemy model
│   ├── inference.py     # YOLO InferenceEngine singleton
│   ├── main.py          # FastAPI app, REST + WebSocket routes
│   ├── requirements.txt
│   └── storage/         # Saved detection images
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── components/
│   │       ├── ImageUploader.jsx
│   │       ├── LiveCamera.jsx
│   │       └── LogHistory.jsx
│   ├── package.json
│   └── vite.config.js
└── README.md
```
