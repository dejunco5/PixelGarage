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

export function formatWhen(iso) {
  try {
    const d = new Date(iso);
    return d.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

// "White/U-Haul" (color + distinct livery), "White" (color only), or "" (neither).
export function formatColorLivery(item) {
  const clean = (s) => {
    const v = (s == null ? "" : String(s)).trim();
    return v && !["unknown", "n/a", "none", "null"].includes(v.toLowerCase()) ? v : "";
  };
  return [clean(item?.color), clean(item?.livery)].filter(Boolean).join("/");
}

