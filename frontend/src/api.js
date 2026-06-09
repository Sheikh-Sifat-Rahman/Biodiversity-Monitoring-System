const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export function apiUrl(path) {
  return `${API_BASE}${path}`;
}

export function streamUrl() {
  if (import.meta.env.VITE_WS_URL) {
    return import.meta.env.VITE_WS_URL;
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host = API_BASE
    ? new URL(API_BASE, window.location.href).host
    : window.location.host;

  return `${protocol}//${host}/api/stream`;
}

export async function getHealth() {
  const response = await fetch(apiUrl("/api/health"));
  if (!response.ok) {
    throw new Error("Backend health check failed.");
  }
  return response.json();
}

export async function uploadImage(file) {
  const formData = new FormData();
  formData.append("file", file);

  let response;
  try {
    response = await fetch(apiUrl("/api/upload"), {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new Error("Backend is not running. Start FastAPI on port 8000, then try again.");
  }

  if (!response.ok) {
    let detail = "";
    try {
      const payload = await response.json();
      detail = payload.detail || payload.error || "";
    } catch {
      detail = "";
    }

    throw new Error(
      detail
        ? `Image upload failed. ${detail}`
        : `Image upload failed. Backend returned ${response.status}.`,
    );
  }

  return response.json();
}

export async function getLogs() {
  const response = await fetch(apiUrl("/api/logs"));
  if (!response.ok) {
    throw new Error("Could not load sighting logs.");
  }
  return response.json();
}
