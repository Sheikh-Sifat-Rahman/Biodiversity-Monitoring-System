const PROMPT_MARKERS = [
  "what is the exact",
  "what is exact",
  "answer with only",
  "shown in this image",
];

export function displaySpeciesName(rawName, fallback = "Unresolved species") {
  if (!rawName || typeof rawName !== "string") {
    return fallback;
  }

  const withoutTags = rawName
    .replace(/<\/?[^>]+>/g, " ")
    .replace(/\bloc_\d+\b/gi, " ")
    .replace(/^vqa\b[:>]?/i, " ")
    .replace(/\s+/g, " ")
    .trim();

  const lower = withoutTags.toLowerCase();
  if (!withoutTags || PROMPT_MARKERS.some((marker) => lower.includes(marker))) {
    return fallback;
  }

  return withoutTags.length > 64 ? `${withoutTags.slice(0, 61).trim()}...` : withoutTags;
}

export function percent(value) {
  return `${Math.round((value || 0) * 100)}%`;
}
