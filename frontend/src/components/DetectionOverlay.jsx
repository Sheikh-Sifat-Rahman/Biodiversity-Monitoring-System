import { displaySpeciesName, percent } from "../formatters.js";

export default function DetectionOverlay({ detections = [] }) {
  return (
    <div className="detection-layer" aria-hidden="true">
      {detections.map((detection, index) => {
        const [x1, y1, x2, y2] = detection.box || [0, 0, 0, 0];
        const left = `${x1 * 100}%`;
        const top = `${y1 * 100}%`;
        const width = `${Math.max(0, x2 - x1) * 100}%`;
        const height = `${Math.max(0, y2 - y1) * 100}%`;
        const speciesName = displaySpeciesName(
          detection.specific_species,
          detection.generic_label || "Wildlife",
        );

        return (
          <div
            className="detection-box"
            key={`${detection.specific_species}-${index}`}
            style={{ left, top, width, height }}
          >
            <span>
              {speciesName} · {percent(detection.confidence)}
            </span>
          </div>
        );
      })}
    </div>
  );
}
