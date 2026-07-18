import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Polyline, Marker, useMap, useMapEvents } from "react-leaflet";
import L from "leaflet";

const dotIcon = (color) =>
  L.divIcon({
    className: "",
    html: `<div style="width:16px;height:16px;border-radius:9999px;background:${color};border:3px solid #fff;box-shadow:0 0 0 2px rgba(0,0,0,.35)"></div>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  });

const START_ICON = dotIcon("#22c55e");
const END_ICON = dotIcon("#ef4444");

function FitOrFollow({ points, follow }) {
  const map = useMap();
  useEffect(() => {
    if (!points.length) return;
    const last = points[points.length - 1];
    if (follow) {
      map.setView([last.lat, last.lng], Math.max(map.getZoom(), 15), { animate: true });
    } else if (points.length >= 2) {
      map.fitBounds(L.latLngBounds(points.map((p) => [p.lat, p.lng])), { padding: [36, 36] });
    } else {
      map.setView([points[0].lat, points[0].lng], 15);
    }
  }, [points, follow, map]);
  return null;
}

function ClickCapture({ onMapClick }) {
  useMapEvents({
    click(e) {
      onMapClick({ lat: e.latlng.lat, lng: e.latlng.lng });
    },
  });
  return null;
}

export default function RouteMap({
  points = [],
  center = [20, 0],
  zoom = 3,
  follow = false,
  height = "60vh",
  onMapClick,
  className = "",
}) {
  const latlngs = points.map((p) => [p.lat, p.lng]);
  // Defer mount one tick to avoid the react-leaflet StrictMode double-init crash.
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setMounted(true), 0);
    return () => clearTimeout(t);
  }, []);
  if (!mounted) {
    return <div className={`w-full bg-muted ${className}`} style={{ height }} data-testid="route-map" />;
  }
  return (
    <MapContainer
      center={center}
      zoom={zoom}
      scrollWheelZoom
      className={`w-full ${className}`}
      style={{ height }}
      data-testid="route-map"
    >
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution="&copy; OpenStreetMap"
      />
      {latlngs.length >= 2 && (
        <Polyline positions={latlngs} pathOptions={{ className: "route-line", weight: 5, opacity: 0.9 }} />
      )}
      {points.length > 0 && <Marker position={latlngs[0]} icon={START_ICON} />}
      {points.length > 1 && <Marker position={latlngs[latlngs.length - 1]} icon={END_ICON} />}
      <FitOrFollow points={points} follow={follow} />
      {onMapClick && <ClickCapture onMapClick={onMapClick} />}
    </MapContainer>
  );
}
