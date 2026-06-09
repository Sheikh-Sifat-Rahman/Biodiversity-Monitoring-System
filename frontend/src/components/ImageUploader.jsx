import { useMemo, useRef, useState } from "react";
import { ImagePlus, Loader2, UploadCloud, X } from "lucide-react";
import { apiUrl, uploadImage } from "../api.js";
import { displaySpeciesName, percent } from "../formatters.js";
import DetectionOverlay from "./DetectionOverlay.jsx";

export default function ImageUploader({ onLogged }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);

  const detections = result?.detections || [];
  const imageUrl = useMemo(() => {
    if (previewUrl) return previewUrl;
    if (result?.image_url) return apiUrl(result.image_url);
    return "";
  }, [previewUrl, result]);

  function chooseFile(nextFile) {
    if (!nextFile) return;
    if (!nextFile.type.startsWith("image/")) {
      setError("Choose an image file.");
      return;
    }

    setFile(nextFile);
    setPreviewUrl(URL.createObjectURL(nextFile));
    setResult(null);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!file || isUploading) return;

    setIsUploading(true);
    setError("");

    try {
      const data = await uploadImage(file);
      if (data.error) {
        setError(data.error);
      }
      setResult(data);
      if (data.logged?.length) {
        onLogged?.();
      }
    } catch (uploadError) {
      setError(uploadError.message);
    } finally {
      setIsUploading(false);
    }
  }

  function clearSelection() {
    setFile(null);
    setPreviewUrl("");
    setResult(null);
    setError("");
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  return (
    <div className="mode-stack">
      <form
        className={`drop-zone ${isDragging ? "dragging" : ""}`}
        onSubmit={handleSubmit}
        onDragOver={(event) => {
          event.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setIsDragging(false);
          chooseFile(event.dataTransfer.files?.[0]);
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          onChange={(event) => chooseFile(event.target.files?.[0])}
        />
        <button className="drop-target" type="button" onClick={() => inputRef.current?.click()}>
          <UploadCloud size={28} aria-hidden="true" />
          <span>{file ? file.name : "Drop an image or select a file"}</span>
        </button>
        <div className="upload-actions">
          <button className="primary-button" type="submit" disabled={!file || isUploading}>
            {isUploading ? <Loader2 className="spin" size={18} /> : <ImagePlus size={18} />}
            <span>{isUploading ? "Analyzing" : "Analyze image"}</span>
          </button>
          <button className="icon-button" type="button" onClick={clearSelection} title="Clear image">
            <X size={18} aria-hidden="true" />
          </button>
        </div>
      </form>

      {error ? <p className="alert">{error}</p> : null}

      <div className="media-stage">
        {imageUrl ? (
          <div className="media-wrapper">
            <img src={imageUrl} alt="Uploaded wildlife candidate" />
            <DetectionOverlay detections={detections} />
          </div>
        ) : (
          <div className="empty-stage">
            <UploadCloud size={42} aria-hidden="true" />
            <span>Image preview appears here.</span>
          </div>
        )}
      </div>

      <DetectionList detections={detections} />
    </div>
  );
}

function DetectionList({ detections }) {
  if (!detections.length) {
    return <p className="muted">No detections yet.</p>;
  }

  return (
    <div className="detection-list">
      {detections.map((detection, index) => (
        <article className="detection-card" key={`${detection.specific_species}-${index}`}>
          <strong>{displaySpeciesName(detection.specific_species, detection.generic_label)}</strong>
          <span>{detection.generic_type} · {detection.generic_label}</span>
          <meter min="0" max="1" value={detection.confidence || 0} />
          <small>{percent(detection.confidence)} combined confidence</small>
        </article>
      ))}
    </div>
  );
}
