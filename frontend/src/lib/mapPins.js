import L from "leaflet";
import { Car, Route as RouteIcon, CalendarDays, Landmark } from "lucide-react";
import { categoryOf } from "@/lib/landmarks";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";

const TYPE_ICON = Object.fromEntries(VEHICLE_TYPES.map((t) => [t.id, t.Icon]));

// Map points (owner, Phase 28 polish): one shape + icon per type, two theme colours. Captures (circle) and routes
// (rounded flag) use --primary; events (calendar tile) and landmarks (teardrop with the category icon) use
// --secondary. Pins are cheap divIcons built from cached SVG strings (no React tree per pin); CSS in index.css
// (`.map-pt`). The same markup draws the layer toggles / legend via <PinGlyph>.

const svgCache = new Map();
// Lucide icon -> SVG markup string, once per icon (reads the icon's node list; plain dot if it isn't available).
export function iconSvg(Icon, size = 14) {
  const key = `${Icon.displayName || Icon.render?.name}:${size}`;
  if (svgCache.has(key)) return svgCache.get(key);
  let inner = "";
  try {
    const node = Icon.render({}, null).props.icon.node;
    inner = node.map(([tag, attrs]) => `<${tag} ${Object.entries(attrs).filter(([k]) => k !== "key")
      .map(([k, v]) => `${k}="${v}"`).join(" ")}/>`).join("");
  } catch {
    inner = '<circle cx="12" cy="12" r="4"/>';
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inner}</svg>`;
  svgCache.set(key, svg);
  return svg;
}

export const PIN_ICON = { capture: Car, route: RouteIcon, event: CalendarDays, landmark: Landmark };

// Pin markup: an outer shape with the icon inside (landmark icons are the category's).
export function pinHtml(kind, { obscured = false, category = null, vehicleType = null, size = 14 } = {}) {  // 14 = icon-sm
  const Icon = kind === "landmark" && category ? categoryOf(category).Icon
    : kind === "capture" ? TYPE_ICON[vehicleType] || Car : PIN_ICON[kind];
  return `<div class="map-pt ${kind}${obscured ? " obscured" : ""}"><span class="map-pt-icon">${iconSvg(Icon, size)}</span></div>`;
}

const iconCache = new Map();
// Shape geometry: [box, anchor] — circles and tiles centre on the point, the flag's pole and the teardrop's tip touch it.
const GEOM = { capture: [[26, 26], [13, 13]], event: [[26, 26], [13, 13]], route: [[26, 34], [2, 33]], landmark: [[26, 26], [13, 31]] };
function cachedIcon(key, kind, opts) {
  if (!iconCache.has(key)) {
    const [iconSize, iconAnchor] = GEOM[kind];
    iconCache.set(key, L.divIcon({ className: "", html: pinHtml(kind, opts), iconSize, iconAnchor, popupAnchor: [0, -iconAnchor[1]] }));
  }
  return iconCache.get(key);
}

// One cached icon per vehicle type (lib/vehicleTypes.js icons; unknown types get the generic car) and precision.
export const carIcon = (obscured = false, vehicleType = null) => {
  const t = TYPE_ICON[vehicleType] ? vehicleType : "Car";
  return cachedIcon(`c${obscured ? 1 : 0}:${t}`, "capture", { obscured, vehicleType: t });
};
export const routeIcon = () => cachedIcon("r", "route", {});
export const eventIcon = () => cachedIcon("e", "event", {});
export const landmarkIcon = (category) => cachedIcon(`l:${category || ""}`, "landmark", { category });

// Cluster: a neutral disc with the count, ringed in segments sized by how much is main (captures + routes)
// vs place (events + landmarks) colour inside.
export function clusterIcon(kinds, count, testid) {
  const size = count < 10 ? 32 : count < 100 ? 38 : count < 1000 ? 44 : 50;
  const label = count >= 10000 ? `${Math.floor(count / 1000)}k` : count >= 1000 ? `${(count / 1000).toFixed(1)}k` : `${count}`;
  const main = (kinds?.scans || 0) + (kinds?.routes || 0);
  const total = Object.values(kinds || {}).reduce((a, b) => a + b, 0) || count;
  const pct = Math.round((main / total) * 100);
  return L.divIcon({
    className: "",
    html: `<div class="map-cluster" data-testid="${testid}" data-count="${count}" data-main="${pct}" style="width:${size}px;height:${size}px;--main:${pct}%"><span>${label}</span></div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}

// "You are here": unchanged ringed, pulsing dot.
export const meIcon = () =>
  L.divIcon({
    className: "",
    html: `<div class="map-pin-me"><span class="map-pin-me-dot"></span></div>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
    popupAnchor: [0, -11],
  });
