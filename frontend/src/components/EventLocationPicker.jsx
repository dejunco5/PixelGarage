import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Circle, useMapEvents, useMap } from "react-leaflet";
import { themeColor } from "@/lib/mapUtils";
import { eventIcon } from "@/lib/mapPins";

const FUZZ_RADIUS_M = 500;

function ClickHandler({ onPick }) {
  useMapEvents({
    click(e) {
      onPick(e.latlng.lat, e.latlng.lng);
    },
  });
  return null;
}

// Reports the current map bounds as a Nominatim viewbox ("west,north,east,south")
// whenever the view settles, so address searches can prefer the visible area.
function ViewportReporter({ onViewport }) {
  const emit = (map) => {
    if (!onViewport) return;
    const b = map.getBounds();
    onViewport(`${b.getWest()},${b.getNorth()},${b.getEast()},${b.getSouth()}`);
  };
  const map = useMapEvents({
    moveend() { emit(map); },
    zoomend() { emit(map); },
  });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { emit(map); }, [map]);
  return null;
}

// Recenters ONLY when `flyToken` changes (programmatic picks: search / address
// lookup / open) — never on a user drag, so fine adjustments don't pan away.
function FlyTo({ lat, lng, flyToken }) {
  const map = useMap();
  useEffect(() => {
    if (lat != null && lng != null) map.setView([lat, lng], Math.max(map.getZoom(), 15));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [flyToken]);
  return null;
}

// Leaflet mis-measures its container when mounted inside a dialog/drawer; nudge it.
function InvalidateOnMount() {
  const map = useMap();
  useEffect(() => {
    const t = setTimeout(() => map.invalidateSize(), 150);
    return () => clearTimeout(t);
  }, [map]);
  return null;
}

export default function EventLocationPicker({ lat, lng, defaultCenter, flyToken, precision, onPick, onViewport }) {
  const hasPin = lat != null && lng != null;
  const center = hasPin ? [lat, lng] : (defaultCenter || [20, 0]);
  const obscured = precision === "obscured";
  const ring = themeColor("--secondary");
  return (
    <div data-testid="event-location-map" data-vaul-no-drag className="overflow-hidden rounded-xl border-2 border-border">
      <MapContainer
        center={center}
        zoom={hasPin ? 15 : (defaultCenter ? 11 : 2)}
        className="h-56 w-full"
        scrollWheelZoom={false}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution="&copy; OpenStreetMap"
        />
        <InvalidateOnMount />
        <ClickHandler onPick={onPick} />
        <ViewportReporter onViewport={onViewport} />
        <FlyTo lat={lat} lng={lng} flyToken={flyToken} />
        {hasPin && obscured && (
          <Circle
            center={[lat, lng]}
            radius={FUZZ_RADIUS_M}
            pathOptions={{ color: ring, fillColor: ring, fillOpacity: 0.15, weight: 2, dashArray: "4 4" }}
          />
        )}
        {hasPin && (
          <Marker
            position={[lat, lng]}
            icon={eventIcon()}
            draggable
            eventHandlers={{
              dragend: (e) => {
                const p = e.target.getLatLng();
                onPick(p.lat, p.lng);
              },
            }}
          />
        )}
      </MapContainer>
    </div>
  );
}
