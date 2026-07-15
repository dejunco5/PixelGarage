import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import { Map as MapIcon, Loader2, User } from "lucide-react";
import api from "@/lib/api";
import MediaToggle from "@/components/MediaToggle";
import { carIcon, formatWhen } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";

function ScanPopup({ point, detail, mode }) {
  const img =
    detail && (mode === "photo" ? detail.original_image : detail.sprite_image || detail.original_image);
  return (
    <div className="w-48">
      <div className="mb-2 h-28 w-full overflow-hidden border border-cyan-400/30 bg-black">
        {img ? (
          <img src={img} alt="scan" className="h-full w-full object-cover" />
        ) : (
          <div className="flex h-full items-center justify-center">
            <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
          </div>
        )}
      </div>
      <p className="font-display text-sm font-bold tracking-tight text-white">
        {point.make} <span className="text-cyan-400">{point.model}</span>
      </p>
      <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-[#A0AAB2]">
        <span className="flex items-center gap-1">
          <User className="h-3 w-3" /> {point.user_name || "Anon"}
        </span>
        <span>{formatWhen(point.created_at)}</span>
      </div>
    </div>
  );
}

export default function MapPage() {
  const [points, setPoints] = useState(null);
  const [details, setDetails] = useState({});
  const [mode, setMode] = useState("sprite");
  const { setUser } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    api
      .get("/map/points")
      .then(({ data }) => setPoints(data))
      .catch((err) => {
        if (err.response?.status === 401) {
          setUser(false);
          navigate("/login", { replace: true });
          return;
        }
        setPoints([]);
      });
  }, [navigate, setUser]);

  const loadDetail = useCallback(
    async (id) => {
      setDetails((prev) => {
        if (prev[id]) return prev;
        api
          .get(`/public/scan/${id}`)
          .then(({ data }) => setDetails((p) => ({ ...p, [id]: data })))
          .catch(() => {});
        return prev;
      });
    },
    []
  );

  const center =
    points && points.length ? [points[0].lat, points[0].lng] : [20, 0];
  const zoom = points && points.length ? 4 : 2;

  return (
    <div data-testid="map-page">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <MapIcon className="h-6 w-6 text-cyan-400" />
          <h1 className="font-display text-3xl font-black tracking-tighter sm:text-4xl">
            SCAN MAP
          </h1>
          {Array.isArray(points) && (
            <span className="font-mono text-sm text-[#4A5568]">
              [{points.length}]
            </span>
          )}
        </div>
        <MediaToggle mode={mode} setMode={setMode} />
      </div>

      {points === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
        </div>
      ) : (
        <div className="relative border border-cyan-400/20">
          <MapContainer
            center={center}
            zoom={zoom}
            className="map-dark h-[68vh] w-full"
            scrollWheelZoom
          >
            <TileLayer
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              attribution="&copy; OpenStreetMap"
            />
            {points.map((p) => (
              <Marker
                key={p.id}
                position={[p.lat, p.lng]}
                icon={carIcon(p.location_precision === "obscured")}
                eventHandlers={{ popupopen: () => loadDetail(p.id) }}
              >
                <Popup>
                  <ScanPopup point={p} detail={details[p.id]} mode={mode} />
                </Popup>
              </Marker>
            ))}
          </MapContainer>
          {points.length === 0 && (
            <div className="pointer-events-none absolute inset-0 z-[400] flex items-center justify-center">
              <p className="border border-cyan-400/30 bg-black/70 px-6 py-3 font-mono text-xs uppercase tracking-[0.2em] text-cyan-400">
                No located scans yet — tag a location when you scan
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
