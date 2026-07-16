import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import { Map as MapIcon, Loader2, User } from "lucide-react";
import api from "@/lib/api";
import { carIcon, formatWhen } from "@/lib/mapUtils";
import AdSlot from "@/components/AdSlot";
import { useAuth } from "@/context/AuthContext";

function ScanPopup({ point, detail }) {
  const navigate = useNavigate();
  const img = detail && (detail.sprite_image || detail.original_image);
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
      <div className="mt-1.5 flex items-center justify-between gap-2">
        <button
          data-testid={`map-driver-${point.id}`}
          onClick={() => point.user_id && navigate(`/u/${point.user_id}`)}
          disabled={!point.user_id}
          className="flex min-w-0 items-center gap-1.5 text-left disabled:cursor-default"
          title={point.user_id ? "View driver profile" : undefined}
        >
          {point.user_picture ? (
            <img
              src={point.user_picture}
              alt="driver"
              className="h-7 w-7 shrink-0 rounded-full object-cover"
            />
          ) : (
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
              <User className="h-3.5 w-3.5" />
            </span>
          )}
          <span className="min-w-0 leading-tight">
            <span className="block font-vt323 text-[10px] uppercase tracking-wider text-muted-foreground">
              Spotted by
            </span>
            <span className="block truncate font-fredoka text-xs font-semibold text-foreground hover:text-primary">
              {point.user_name || "Anon"}
            </span>
          </span>
        </button>
        <span className="shrink-0 font-nunito text-[10px] text-muted-foreground">
          {formatWhen(point.created_at)}
        </span>
      </div>
    </div>
  );
}

export default function MapPage() {
  const [points, setPoints] = useState(null);
  const [details, setDetails] = useState({});
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const markerRefs = useRef({});

  const focusLat = parseFloat(searchParams.get("lat"));
  const focusLng = parseFloat(searchParams.get("lng"));
  const focusId = searchParams.get("id");
  const hasFocus = !Number.isNaN(focusLat) && !Number.isNaN(focusLng);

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

  const center = hasFocus
    ? [focusLat, focusLng]
    : points && points.length
    ? [points[0].lat, points[0].lng]
    : [20, 0];
  const zoom = hasFocus ? 15 : points && points.length ? 4 : 2;

  // Auto-open the popup for the focused scan when arriving from the feed.
  useEffect(() => {
    if (!hasFocus || !focusId || !points) return;
    const t = setTimeout(() => {
      const m = markerRefs.current[focusId];
      if (m) m.openPopup();
    }, 500);
    return () => clearTimeout(t);
  }, [hasFocus, focusId, points]);

  return (
    <div data-testid="map-page">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <MapIcon className="h-5 w-5" />
          </span>
          <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Scan Map
          </h1>
          {Array.isArray(points) && <span className="chip">{points.length}</span>}
        </div>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Every located scan, pinned across the globe. Explore where rides have been spotted and see
        the world through pixel eyes — then tag a location on your next scan to leave your mark.
      </p>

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
                ref={(m) => {
                  if (m) markerRefs.current[p.id] = m;
                }}
                eventHandlers={{ popupopen: () => loadDetail(p.id) }}
              >
                <Popup>
                  <ScanPopup point={p} detail={details[p.id]} />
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

      <AdSlot slot="" testid="ad-map-bottom" className="mt-6" />
    </div>
  );
}
