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
      <div className="mb-2 h-28 w-full overflow-hidden rounded-lg border-2 border-border bg-muted">
        {img ? (
          <img src={img} alt="scan" className="h-full w-full object-cover" />
        ) : (
          <div className="flex h-full items-center justify-center">
            <Loader2 className="h-5 w-5 animate-spin text-primary" />
          </div>
        )}
      </div>
      <p className="font-fredoka text-sm font-semibold text-foreground">
        {point.make} <span className="text-primary">{point.model}</span>
      </p>
      <div className="mt-1 flex items-center justify-between font-nunito text-xs text-muted-foreground">
        <span className="flex items-center gap-1 font-semibold">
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

  const loadDetail = useCallback((id) => {
    setDetails((prev) => {
      if (prev[id]) return prev;
      api
        .get(`/public/scan/${id}`)
        .then(({ data }) => setDetails((p) => ({ ...p, [id]: data })))
        .catch(() => {});
      return prev;
    });
  }, []);

  const center = points && points.length ? [points[0].lat, points[0].lng] : [20, 0];
  const zoom = points && points.length ? 4 : 2;

  return (
    <div data-testid="map-page">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <MapIcon className="h-5 w-5" />
          </span>
          <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Scan Map
          </h1>
          {Array.isArray(points) && <span className="chip">{points.length}</span>}
        </div>
        <MediaToggle mode={mode} setMode={setMode} />
      </div>

      {points === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : (
        <div className="card-cozy relative overflow-hidden p-0">
          <MapContainer
            center={center}
            zoom={zoom}
            className="h-[68vh] w-full"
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
              <p className="card-cozy px-6 py-3 font-nunito text-sm text-muted-foreground">
                No located scans yet — tag a location when you scan
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
