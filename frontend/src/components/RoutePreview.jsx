import { useEffect } from "react";
import { MapContainer, TileLayer, Polyline, CircleMarker, useMap } from "react-leaflet";
import { Route as RouteIcon } from "lucide-react";

// Fit the map viewport to the full route path once it mounts.
function FitPath({ positions }) {
  const map = useMap();
  useEffect(() => {
    if (positions.length < 2) return;
    const t = setTimeout(() => {
      try {
        map.fitBounds(positions, { padding: [12, 12] });
        map.invalidateSize();
      } catch {
        /* ignore */
      }
    }, 80);
    return () => clearTimeout(t);
  }, [map, positions]);
  return null;
}

// Minimap of a route path rendered over an actual OpenStreetMap tile underlay.
// Non-interactive (pointer-events disabled) so it never steals clicks from the
// surrounding card / popup.
export default function RoutePreview({ path = [], className = "" }) {
  const pts = (path || []).filter((p) => p && p.lat != null && p.lng != null);

  if (pts.length < 2) {
    return (
      <div className={`flex items-center justify-center bg-muted text-muted-foreground ${className}`}>
        <RouteIcon className="h-8 w-8 opacity-40" />
      </div>
    );
  }

  const positions = pts.map((p) => [p.lat, p.lng]);
  const start = positions[0];
  const end = positions[positions.length - 1];

  return (
    <div className={`overflow-hidden ${className}`} data-testid="route-preview">
      <MapContainer
        center={start}
        zoom={13}
        dragging={false}
        scrollWheelZoom={false}
        doubleClickZoom={false}
        touchZoom={false}
        boxZoom={false}
        keyboard={false}
        zoomControl={false}
        attributionControl={false}
        className="h-full w-full"
        style={{ pointerEvents: "none", background: "transparent" }}
      >
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        <Polyline positions={positions} pathOptions={{ color: "#f97316", weight: 4, opacity: 0.9 }} />
        <CircleMarker
          center={start}
          radius={5}
          pathOptions={{ color: "#fff", weight: 2, fillColor: "#22c55e", fillOpacity: 1 }}
        />
        <CircleMarker
          center={end}
          radius={5}
          pathOptions={{ color: "#fff", weight: 2, fillColor: "#ef4444", fillOpacity: 1 }}
        />
        <FitPath positions={positions} />
      </MapContainer>
    </div>
  );
}
