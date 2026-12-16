import { useEffect, useRef } from "react";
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

// Draws the route line with a "trace" animation once the map has settled.
function DrawAnimator({ polyRef }) {
  const map = useMap();
  useEffect(() => {
    if (document.documentElement.classList.contains("reduce-motion")) return;
    let ran = false;
    const draw = () => {
      if (ran) return;
      const layer = polyRef.current;
      const el = layer && layer._path;
      if (!el) return;
      let len;
      try {
        len = el.getTotalLength();
      } catch {
        return;
      }
      if (!len) return;
      ran = true;
      el.style.transition = "none";
      el.style.strokeDasharray = String(len);
      el.style.strokeDashoffset = String(len);
      el.getBoundingClientRect(); // force reflow
      requestAnimationFrame(() => {
        el.style.transition = "stroke-dashoffset 1.4s ease-in-out";
        el.style.strokeDashoffset = "0";
      });
    };
    map.on("moveend", draw);
    const t = setTimeout(draw, 700); // fallback if the map never moves
    return () => {
      map.off("moveend", draw);
      clearTimeout(t);
    };
  }, [map, polyRef]);
  return null;
}

// Minimap of a route path over an actual OpenStreetMap tile underlay.
// Non-interactive (pointer-events disabled) so it never steals clicks. The
// route line animates in with a trace effect (unless reduced-motion is on).
export default function RoutePreview({ path = [], className = "", animate = true }) {
  const pts = (path || []).filter((p) => p && p.lat != null && p.lng != null);
  const polyRef = useRef(null);

  if (pts.length < 2) {
    return (
      <div className={`flex items-center justify-center bg-muted text-muted-foreground ${className}`}>
        <RouteIcon className="icon-art opacity-40" />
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
        <Polyline
          ref={polyRef}
          positions={positions}
          pathOptions={{ className: "route-line", weight: 4, opacity: 0.9 }}
        />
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
        {animate && <DrawAnimator polyRef={polyRef} />}
      </MapContainer>
    </div>
  );
}
