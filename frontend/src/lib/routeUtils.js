import {
  Sun, CloudSun, Cloud, CloudFog, CloudDrizzle,
  CloudRain, CloudRainWind, CloudSnow, CloudLightning,
} from "lucide-react";

const WEATHER_ICONS = {
  Sun, CloudSun, Cloud, CloudFog, CloudDrizzle,
  CloudRain, CloudRainWind, CloudSnow, CloudLightning,
};

export function weatherIcon(name) {
  return WEATHER_ICONS[name] || Cloud;
}

export function haversineKm(a, b) {
  const R = 6371;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(b[0] - a[0]);
  const dLng = toRad(b[1] - a[1]);
  const lat1 = toRad(a[0]);
  const lat2 = toRad(b[0]);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function pathDistanceKm(points) {
  let total = 0;
  for (let i = 1; i < points.length; i++) {
    total += haversineKm(
      [points[i - 1].lat, points[i - 1].lng],
      [points[i].lat, points[i].lng]
    );
  }
  return total;
}

export function formatDistance(km) {
  if (km == null) return "—";
  let unit = "km";
  try {
    const u = localStorage.getItem("pg-distance-unit");
    if (u === "mi") unit = "mi";
  } catch {
    /* ignore */
  }
  if (unit === "mi") {
    const mi = km * 0.621371;
    if (mi < 0.1) return `${Math.round(mi * 5280)} ft`;
    return `${mi.toFixed(1)} mi`;
  }
  if (km < 1) return `${Math.round(km * 1000)} m`;
  return `${km.toFixed(1)} km`;
}

export function formatTemp(c) {
  if (c == null) return "—";
  let unit = "C";
  try {
    if (localStorage.getItem("pg-temp-unit") === "F") unit = "F";
  } catch {
    /* ignore */
  }
  if (unit === "F") return `${Math.round((c * 9) / 5 + 32)}°F`;
  return `${Math.round(c)}°C`;
}

export function formatDuration(sec) {
  if (sec == null) return null;
  const s = Math.max(0, Math.round(sec));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = s % 60;
  if (h > 0) return `${h}h ${String(m).padStart(2, "0")}m`;
  return `${m}m ${String(ss).padStart(2, "0")}s`;
}

export function formatDrivenDate(iso) {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return "";
  }
}

export function parseGpx(text) {
  const doc = new DOMParser().parseFromString(text, "application/xml");
  let nodes = [...doc.getElementsByTagName("trkpt")];
  if (!nodes.length) nodes = [...doc.getElementsByTagName("rtept")];
  if (!nodes.length) nodes = [...doc.getElementsByTagName("wpt")];
  return nodes
    .map((n) => ({
      lat: parseFloat(n.getAttribute("lat")),
      lng: parseFloat(n.getAttribute("lon")),
    }))
    .filter((p) => !Number.isNaN(p.lat) && !Number.isNaN(p.lng));
}

// Route stats line (cards + info page): distance · time · weather, missing parts skipped.
export function routeStatParts(r) {
  const w = r?.weather;
  return [
    ["distance", r?.distance_km != null ? formatDistance(r.distance_km) : ""],
    ["duration", r?.duration_sec != null ? formatDuration(r.duration_sec) : ""],
    ["weather", w?.temp_c != null ? [formatTemp(w.temp_c), w.label].filter(Boolean).join(" ") : ""],
  ].filter(([, v]) => v);
}
