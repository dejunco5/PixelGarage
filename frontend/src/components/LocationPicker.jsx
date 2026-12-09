import { useState, useEffect } from "react";
import { MapContainer, TileLayer, Marker, Circle, useMapEvents, useMap } from "react-leaflet";
import { MapPin, LocateFixed } from "lucide-react";
import { carIcon, themeColor } from "@/lib/mapUtils";
import PrecisionToggle from "@/components/PrecisionToggle";

function ClickHandler({ onPick }) {
  useMapEvents({
    click(e) {
      onPick(e.latlng.lat, e.latlng.lng);
    },
  });
  return null;
}

function Recenter({ location }) {
  const map = useMap();
  useEffect(() => {
    if (location) map.setView([location.lat, location.lng], 13);
  }, [location, map]);
  return null;
}

export default function LocationPicker({
  location,
  setLocation,
  precision,
  setPrecision,
  enabled,
  setEnabled,
  photoLocation,
}) {
  const [status, setStatus] = useState("");
  const [method, setMethod] = useState(null);

  useEffect(() => {
    if (!enabled) setMethod(null);
  }, [enabled]);

  const useMyLocation = () => {
    setMethod("gps");
    if (!navigator.geolocation) {
      setStatus("Geolocation not supported — tap the map to drop a pin.");
      setEnabled(true);
      return;
    }
    setStatus("Locating…");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocation({ lat: pos.coords.latitude, lng: pos.coords.longitude });
        setEnabled(true);
        setStatus("");
      },
      () => {
        setEnabled(true);
        setStatus("Permission denied — tap the map to drop a pin manually.");
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  return (
    <div data-testid="location-picker" className="card-cozy mt-5 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 font-fredoka text-base font-semibold text-foreground">
          <MapPin className="h-4 w-4 text-primary" /> Tag scan location
          <span className="font-nunito text-sm font-normal text-muted-foreground">(optional)</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            data-testid="use-my-location"
            onClick={useMyLocation}
            className={`flex items-center gap-2 rounded-full border-2 px-3 py-2 font-fredoka text-sm font-semibold transition-colors ${
              method === "gps" ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:text-foreground"
            }`}
          >
            <LocateFixed className="h-3.5 w-3.5" /> Use my location
          </button>
          <button
            type="button"
            data-testid="choose-on-map"
            onClick={() => {
              setMethod("map");
              setEnabled(true);
              setStatus("Tap the map to drop a pin, or drag it to adjust.");
            }}
            className={`flex items-center gap-2 rounded-full border-2 px-3 py-2 font-fredoka text-sm font-semibold transition-colors ${
              method === "map" ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:text-foreground"
            }`}
          >
            <MapPin className="h-3.5 w-3.5" /> Choose on map
          </button>
          {photoLocation && (
            <button
              type="button"
              data-testid="use-photo-location"
              onClick={() => {
                setMethod("photo");
                setLocation({ lat: photoLocation.lat, lng: photoLocation.lng });
                setEnabled(true);
                setStatus("Using the photo's location — tap or drag to adjust.");
              }}
              className={`flex items-center gap-2 rounded-full border-2 px-3 py-2 font-fredoka text-sm font-semibold transition-colors ${
                method === "photo" ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:text-foreground"
              }`}
            >
              <MapPin className="h-3.5 w-3.5" /> Use photo location
            </button>
          )}
          {enabled && (
            <button
              type="button"
              data-testid="clear-location"
              onClick={() => {
                setEnabled(false);
                setLocation(null);
                setStatus("");
              }}
              className="btn-ghost-cozy px-3 py-2 text-sm"
            >
              Remove
            </button>
          )}
        </div>
      </div>

      {enabled && (
        <>
          <div className="mt-4 overflow-hidden rounded-xl border-2 border-border">
            <MapContainer
              center={location ? [location.lat, location.lng] : [20, 0]}
              zoom={location ? 13 : 2}
              className="h-56 w-full"
              scrollWheelZoom={false}
            >
              <TileLayer
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                attribution="&copy; OpenStreetMap"
              />
              <ClickHandler onPick={(lat, lng) => setLocation({ lat, lng })} />
              <Recenter location={location} />
              {location && precision === "obscured" && (
                <Circle
                  center={[location.lat, location.lng]}
                  radius={500}
                  pathOptions={(() => { const c = themeColor("--primary"); return { color: c, fillColor: c, fillOpacity: 0.15, weight: 2, dashArray: "4 4" }; })()}
                />
              )}
              {location && (
                <Marker
                  position={[location.lat, location.lng]}
                  icon={carIcon(precision === "obscured")}
                  draggable
                  eventHandlers={{
                    dragend: (e) => {
                      const { lat, lng } = e.target.getLatLng();
                      setLocation({ lat, lng });
                    },
                  }}
                />
              )}
            </MapContainer>
          </div>

          <p className="mt-3 font-nunito text-sm text-muted-foreground">
            {status || "Tap the map or drag the pin to adjust."}
          </p>

          {location && (
            <div className="mt-3">
              <PrecisionToggle
                precision={precision}
                setPrecision={setPrecision}
                exactHelp="The exact pin is shown to everyone."
                fuzzyHelp="Only an approximate area is shared — the exact spot stays private."
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
