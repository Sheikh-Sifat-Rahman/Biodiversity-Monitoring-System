import { useEffect, useState } from "react";
import { CalendarClock, ImageOff } from "lucide-react";
import { apiUrl, getLogs } from "../api.js";
import { displaySpeciesName, percent } from "../formatters.js";

export default function LogHistory({ refreshToken }) {
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    setLoading(true);
    getLogs()
      .then((data) => {
        if (!cancelled) {
          setLogs(data.logs || []);
          setError("");
        }
      })
      .catch((loadError) => {
        if (!cancelled) {
          setError(loadError.message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [refreshToken]);

  if (loading) {
    return <p className="muted">Loading sightings...</p>;
  }

  if (error) {
    return <p className="alert">{error}</p>;
  }

  if (!logs.length) {
    return (
      <div className="empty-history">
        <CalendarClock size={34} aria-hidden="true" />
        <span>No sightings logged yet.</span>
      </div>
    );
  }

  return (
    <div className="log-list">
      {logs.map((log) => (
        <article className="log-card" key={log.id}>
          <div className="thumb">
            {log.image_url ? (
              <img src={apiUrl(log.image_url)} alt={displaySpeciesName(log.specific_species)} />
            ) : (
              <ImageOff size={22} aria-hidden="true" />
            )}
          </div>
          <div className="log-body">
            <strong title={log.specific_species}>
              {displaySpeciesName(log.specific_species, log.generic_type)}
            </strong>
            <span>{log.generic_type}</span>
            <small>{formatDate(log.timestamp)}</small>
          </div>
          <b>{percent(log.confidence_score)}</b>
        </article>
      ))}
    </div>
  );
}

function formatDate(value) {
  if (!value) return "Unknown time";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}
