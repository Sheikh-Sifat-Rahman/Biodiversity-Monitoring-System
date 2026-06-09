import { useEffect, useMemo, useState } from "react";
import { Activity, Camera, ImageUp, RefreshCw, Wifi, WifiOff } from "lucide-react";
import { getHealth } from "./api.js";
import ImageUploader from "./components/ImageUploader.jsx";
import LiveCamera from "./components/LiveCamera.jsx";
import LogHistory from "./components/LogHistory.jsx";

export default function App() {
  const [activeView, setActiveView] = useState("upload");
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");
  const [refreshToken, setRefreshToken] = useState(0);

  useEffect(() => {
    let cancelled = false;

    getHealth()
      .then((data) => {
        if (!cancelled) {
          setHealth(data);
          setHealthError("");
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setHealth(null);
          setHealthError(error.message);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const status = useMemo(() => {
    if (health) return { label: "Backend online", tone: "online", icon: Wifi };
    return { label: healthError || "Backend unavailable", tone: "offline", icon: WifiOff };
  }, [health, healthError]);

  const StatusIcon = status.icon;

  function refreshLogs() {
    setRefreshToken((value) => value + 1);
  }

  return (
    <main className="app-shell">
      <section className="topbar" aria-label="Wildlife Tracker overview">
        <div>
          <p className="eyebrow">Local AI wildlife detection</p>
          <h1>Wildlife Tracker</h1>
        </div>
        <div className={`system-pill ${status.tone}`}>
          <StatusIcon size={18} aria-hidden="true" />
          <span>{status.label}</span>
        </div>
      </section>

      <section className="status-grid" aria-label="System details">
        <div className="metric">
          <span>Pipeline</span>
          <strong>{health?.inference?.pipeline || "Waiting for API"}</strong>
        </div>
        <div className="metric">
          <span>Device</span>
          <strong>{health?.inference?.gpu_name || health?.inference?.device || "Unknown"}</strong>
        </div>
        <div className="metric">
          <span>Detector</span>
          <strong>{health?.inference?.detector_model || "YOLOv8-L"}</strong>
        </div>
      </section>

      <section className="workspace">
        <div className="panel control-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Detection mode</p>
              <h2>Analyze wildlife</h2>
            </div>
            <div className="segmented" role="tablist" aria-label="Detection mode">
              <button
                type="button"
                className={activeView === "upload" ? "active" : ""}
                onClick={() => setActiveView("upload")}
                role="tab"
                aria-selected={activeView === "upload"}
                title="Upload image"
              >
                <ImageUp size={17} aria-hidden="true" />
                <span>Image</span>
              </button>
              <button
                type="button"
                className={activeView === "camera" ? "active" : ""}
                onClick={() => setActiveView("camera")}
                role="tab"
                aria-selected={activeView === "camera"}
                title="Live camera"
              >
                <Camera size={17} aria-hidden="true" />
                <span>Camera</span>
              </button>
            </div>
          </div>

          {activeView === "upload" ? (
            <ImageUploader onLogged={refreshLogs} />
          ) : (
            <LiveCamera onLogged={refreshLogs} />
          )}
        </div>

        <div className="panel history-panel">
          <div className="panel-header compact">
            <div>
              <p className="eyebrow">Sightings</p>
              <h2>Log history</h2>
            </div>
            <button className="icon-button" type="button" onClick={refreshLogs} title="Refresh logs">
              <RefreshCw size={18} aria-hidden="true" />
            </button>
          </div>
          <LogHistory refreshToken={refreshToken} />
        </div>
      </section>

      <footer className="app-footer">
        <Activity size={16} aria-hidden="true" />
        <span>Runs locally through FastAPI at port 8000 and Vite at port 5173.</span>
      </footer>
    </main>
  );
}
