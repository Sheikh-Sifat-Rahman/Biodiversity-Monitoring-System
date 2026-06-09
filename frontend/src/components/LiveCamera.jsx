import { useEffect, useRef, useState } from "react";
import { Camera, Loader2, Square } from "lucide-react";
import { streamUrl } from "../api.js";
import { displaySpeciesName, percent } from "../formatters.js";
import DetectionOverlay from "./DetectionOverlay.jsx";

const FRAME_INTERVAL_MS = 900;

export default function LiveCamera({ onLogged }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const socketRef = useRef(null);
  const streamRef = useRef(null);
  const timerRef = useRef(null);
  const inFlightRef = useRef(false);
  const [detections, setDetections] = useState([]);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");

  const running = status === "connecting" || status === "streaming";

  useEffect(() => {
    return () => stopCamera();
  }, []);

  async function startCamera() {
    if (running) return;

    setStatus("connecting");
    setError("");
    setDetections([]);

    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "environment" },
        audio: false,
      });
      streamRef.current = mediaStream;

      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
        await videoRef.current.play();
      }

      const socket = new WebSocket(streamUrl());
      socketRef.current = socket;

      socket.addEventListener("open", () => {
        setStatus("streaming");
        timerRef.current = window.setInterval(sendFrame, FRAME_INTERVAL_MS);
        sendFrame();
      });

      socket.addEventListener("message", (event) => {
        inFlightRef.current = false;
        const payload = JSON.parse(event.data);
        if (payload.error) {
          setError(payload.error);
        }
        setDetections(payload.detections || []);
        if (payload.detections?.some((detection) => detection.confidence > 0.75)) {
          onLogged?.();
        }
      });

      socket.addEventListener("error", () => {
        setError("Could not connect to the live inference stream.");
      });

      socket.addEventListener("close", () => {
        inFlightRef.current = false;
        if (timerRef.current) {
          window.clearInterval(timerRef.current);
          timerRef.current = null;
        }
        setStatus("idle");
      });
    } catch (cameraError) {
      setStatus("idle");
      setError(cameraError.message);
      stopCamera();
    }
  }

  function stopCamera() {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }

    if (socketRef.current && socketRef.current.readyState <= WebSocket.OPEN) {
      socketRef.current.close();
    }
    socketRef.current = null;
    inFlightRef.current = false;

    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setStatus("idle");
  }

  function sendFrame() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const socket = socketRef.current;

    if (!video || !canvas || !socket || socket.readyState !== WebSocket.OPEN || inFlightRef.current) {
      return;
    }

    const width = video.videoWidth;
    const height = video.videoHeight;
    if (!width || !height) return;

    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0, width, height);

    canvas.toBlob(
      (blob) => {
        if (!blob || socket.readyState !== WebSocket.OPEN || inFlightRef.current) return;
        inFlightRef.current = true;
        socket.send(blob);
      },
      "image/jpeg",
      0.72,
    );
  }

  return (
    <div className="mode-stack">
      <div className="camera-actions">
        <button className="primary-button" type="button" onClick={startCamera} disabled={running}>
          {status === "connecting" ? <Loader2 className="spin" size={18} /> : <Camera size={18} />}
          <span>{status === "connecting" ? "Connecting" : "Start camera"}</span>
        </button>
        <button className="secondary-button" type="button" onClick={stopCamera} disabled={!running}>
          <Square size={16} aria-hidden="true" />
          <span>Stop</span>
        </button>
        <span className={`stream-state ${running ? "live" : ""}`}>{running ? "Live" : "Idle"}</span>
      </div>

      {error ? <p className="alert">{error}</p> : null}

      <div className="media-stage camera-stage">
        {running && (
          <div className="media-wrapper">
            <video ref={videoRef} playsInline muted />
            <DetectionOverlay detections={detections} />
          </div>
        )}
        {!running && (
          <div className="empty-stage">
            <Camera size={42} aria-hidden="true" />
            <span>Camera feed appears here.</span>
          </div>
        )}
      </div>
      <canvas ref={canvasRef} hidden />

      <div className="detection-list">
        {detections.length ? (
          detections.map((detection, index) => (
            <article className="detection-card" key={`${detection.specific_species}-${index}`}>
              <strong>{displaySpeciesName(detection.specific_species, detection.generic_label)}</strong>
              <span>{detection.generic_type} · {detection.generic_label}</span>
              <small>{percent(detection.confidence)} confidence</small>
            </article>
          ))
        ) : (
          <p className="muted">Live detections will appear as frames are processed.</p>
        )}
      </div>
    </div>
  );
}
