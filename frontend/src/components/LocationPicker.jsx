import { useState, useEffect } from "react";
import { MapContainer, TileLayer, Marker, useMapEvents, useMap } from "react-leaflet";
import { MapPin, LocateFixed, ShieldCheck, ShieldOff } from "lucide-react";
import { carIcon } from "@/lib/mapUtils";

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
}) {
  const [status, setStatus] = useState("");

  const useMyLocation = () => {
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

  const precisionBtn = (val, label, Icon) => (
    <button
      type="button"
      data-testid={`precision-${val}`}
      onClick={() => setPrecision(val)}
      className={`flex items-center gap-2 px-3 py-2 font-mono text-[11px] uppercase tracking-[0.1em] border transition-colors duration-150 ${
        precision === val
          ? "border-[#ff00ff] bg-[#ff00ff] text-black"
          : "border-[#ff00ff]/30 text-[#ff00ff] hover:border-[#ff00ff]"
      }`}
    >
      <Icon className="h-3.5 w-3.5" />
      {label}
    </button>
  );

  return (
    <div data-testid="location-picker" className="mt-5 border border-cyan-400/20 bg-[#0b0c10] p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-[0.15em] text-cyan-400">
          <MapPin className="h-4 w-4" /> Tag scan location
          <span className="text-[#4A5568]">(optional)</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            data-testid="use-my-location"
            onClick={useMyLocation}
            className="flex items-center gap-2 border border-cyan-400 px-3 py-2 font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-cyan-400 transition-colors duration-150 hover:bg-cyan-400 hover:text-black"
          >
            <LocateFixed className="h-3.5 w-3.5" /> Use my location
          </button>
          {enabled && (
            <button
              type="button"
              data-testid="clear-location"
              onClick={() => {
                setEnabled(false);
                setLocation(null);
                setStatus("");
              }}
              className="border border-[#4A5568] px-3 py-2 font-mono text-[11px] uppercase tracking-[0.1em] text-[#A0AAB2] transition-colors duration-150 hover:border-white hover:text-white"
            >
              Remove
            </button>
          )}
        </div>
      </div>

      {enabled && (
        <>
          <div className="mt-4 overflow-hidden border border-cyan-400/20">
            <MapContainer
              center={location ? [location.lat, location.lng] : [20, 0]}
              zoom={location ? 13 : 2}
              className="map-dark h-56 w-full"
              scrollWheelZoom={false}
            >
              <TileLayer
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                attribution="&copy; OpenStreetMap"
              />
              <ClickHandler
                onPick={(lat, lng) => setLocation({ lat, lng })}
              />
              <Recenter location={location} />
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

          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <p className="font-mono text-[11px] text-[#A0AAB2]">
              {status || "Tap the map or drag the pin to adjust."}
            </p>
            <div className="flex gap-2">
              {precisionBtn("exact", "Exact", ShieldOff)}
              {precisionBtn("obscured", "Obscured", ShieldCheck)}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
