// Resolve a theme CSS variable (e.g. "--secondary") to a concrete hsl() string
// so Leaflet SVG paths (Circle) can use it — CSS var() doesn't resolve in SVG attrs.
export function themeColor(varName, fallback = "#3b82f6") {
  if (typeof window === "undefined") return fallback;
  const v = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
  return v ? `hsl(${v})` : fallback;
}

// Great-circle distance in km between two {lat,lng} points.
export function haversineKm(a, b) {
  const R = 6371;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(b.lat - a.lat);
  const dLng = toRad(b.lng - a.lng);
  const lat1 = toRad(a.lat);
  const lat2 = toRad(b.lat);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export function formatWhen(iso, { year = false } = {}) {
  try {
    const d = new Date(iso);
    return d.toLocaleString(undefined, {
      ...(year ? { year: "numeric" } : {}),
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

// Build a readable place label from a Nominatim address object.
// US → "City, CA" (2-letter state code); elsewhere → "City, State" or "City, Country".
export function placeLabelFromAddress(address) {
  const a = address || {};
  const city = a.city || a.town || a.village || a.hamlet || a.suburb || a.county;
  const iso = a["ISO3166-2-lvl4"] || "";
  const isUS = iso.startsWith("US-") || a.country_code === "us";
  const region = isUS && iso.includes("-") ? iso.split("-")[1] : a.state || a.country;
  return [city, region].filter(Boolean).join(", ");
}

// "White/U-Haul" (color + distinct livery), "White" (color only), or "" (neither).
export function formatColorLivery(item) {
  const clean = (s) => {
    const v = (s == null ? "" : String(s)).trim();
    return v && !["unknown", "n/a", "none", "null"].includes(v.toLowerCase()) ? v : "";
  };
  return [clean(item?.color), clean(item?.livery)].filter(Boolean).join("/");
}

// The vehicle's trim/variant (e.g. "GT", "Dark Horse"), or "" when unknown/blank.
export function formatTrim(item) {
  const v = (item?.trim == null ? "" : String(item.trim)).trim();
  return v && !["unknown", "n/a", "none", "null"].includes(v.toLowerCase()) ? v : "";
}


// Leaflet draws a marker at its literal longitude, but the server answers in -180..180. Past the antimeridian
// (or on a world copy) that put items in a copy that's off screen. Shift each pin / cluster (and its bounds) by
// whole turns into the copy centred on the view, so every item shows exactly once where the user is looking.
export function wrapLng(lng, centerLng) {
  return lng + 360 * Math.round((centerLng - lng) / 360);
}

export function toWorldCopy(view, centerLng) {
  const pins = {};
  for (const [k, list] of Object.entries(view.pins)) pins[k] = list.map((p) => ({ ...p, lng: wrapLng(p.lng, centerLng) }));
  const clusters = view.clusters.map((c) => {
    const lng = wrapLng(c.lng, centerLng);
    const d = lng - c.lng;
    const [s, w, n, e] = c.bounds;
    return { ...c, lng, bounds: [s, w + d, n, e + d] };
  });
  return { ...view, pins, clusters };
}
