import L from "leaflet";

export const carIcon = (obscured = false) =>
  L.divIcon({
    className: "",
    html: `<div class="map-pin ${obscured ? "obscured" : ""}"></div>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
    popupAnchor: [0, -8],
  });

export const routeIcon = () =>
  L.divIcon({
    className: "",
    html: `<div class="map-pin route"></div>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
    popupAnchor: [0, -8],
  });

export const eventIcon = () =>
  L.divIcon({
    className: "",
    html: `<div class="map-pin event"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
    popupAnchor: [0, -11],
  });

// Landmark (Phase 25): a teardrop in the place colour, distinct in shape from every other pin.
export const landmarkIcon = () =>
  L.divIcon({
    className: "",
    html: `<div class="map-pin landmark"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 17],
    popupAnchor: [0, -16],
  });

// Server-side cluster (Phase 21): a card-coloured disc ringed in the layer's pin colour, with the count.
export const clusterIcon = (kind, count, testid) => {
  const size = count < 10 ? 30 : count < 100 ? 36 : count < 1000 ? 42 : 48;
  const label = count >= 10000 ? `${Math.floor(count / 1000)}k` : count >= 1000 ? `${(count / 1000).toFixed(1)}k` : `${count}`;
  return L.divIcon({
    className: "",
    html: `<div class="map-cluster ${kind}" data-testid="${testid}" data-count="${count}" style="width:${size}px;height:${size}px">${label}</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
};

// Distinct "You are here" marker: a ringed dot that stands apart from scan/route pins.
export const meIcon = () =>
  L.divIcon({
    className: "",
    html: `<div class="map-pin-me"><span class="map-pin-me-dot"></span></div>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
    popupAnchor: [0, -11],
  });

// Resolve a theme CSS variable (e.g. "--event-pin") to a concrete hsl() string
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

