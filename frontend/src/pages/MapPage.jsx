import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import { Map as MapIcon, Loader2, User, Route as RouteIcon, Clock } from "lucide-react";
import api from "@/lib/api";
import { carIcon, routeIcon, formatWhen } from "@/lib/mapUtils";
import RoutePreview from "@/components/RoutePreview";
import { formatDistance, formatDuration, formatTemp, weatherIcon } from "@/lib/routeUtils";
import AdSlot from "@/components/AdSlot";
import { useAuth } from "@/context/AuthContext";

function RoutePopup({ r }) {
  const navigate = useNavigate();
  const WeatherIcon = weatherIcon(r.weather?.icon);
  return (
    <div
      data-testid={`map-route-card-${r.id}`}
      onClick={() => navigate(`/routes/${r.id}`, { state: { from: "/feed?tab=routes" } })}
      className="w-52 cursor-pointer"
    >
      <div className="mb-2 h-28 w-full overflow-hidden rounded-lg border-2 border-border bg-muted p-1">
        <RoutePreview path={r.path} className="h-full w-full" />
      </div>
      <span
        data-testid={`map-route-title-${r.id}`}
        className="block w-full truncate text-left font-fredoka text-sm font-semibold text-foreground hover:text-primary"
      >
        {r.name}
      </span>
      <p className="mt-0.5 flex items-center gap-2 font-vt323 text-xs uppercase tracking-wider text-muted-foreground">
        <RouteIcon className="h-3 w-3 text-primary" /> {formatDistance(r.distance_km)}
        {r.duration_sec != null && (
          <>
            <Clock className="h-3 w-3" /> {formatDuration(r.duration_sec)}
          </>
        )}
      </p>
      {r.weather?.temp_c != null && (
        <p className="mt-0.5 flex items-center gap-1.5 font-vt323 text-xs uppercase tracking-wider text-muted-foreground">
          <WeatherIcon className="h-3 w-3 text-primary" /> {formatTemp(r.weather.temp_c)}
          {r.weather.label && <span className="normal-case">· {r.weather.label}</span>}
        </p>
      )}
      <div className="mt-1.5 flex items-center justify-between gap-2">
        <button
          data-testid={`map-route-driver-${r.id}`}
          onClick={(e) => {
            e.stopPropagation();
            if (r.user_id) navigate(`/u/${r.user_id}`);
          }}
          disabled={!r.user_id}
          className="flex min-w-0 items-center gap-1.5 text-left disabled:cursor-default"
        >
          {r.user_picture ? (
            <img src={r.user_picture} alt="driver" className="h-7 w-7 shrink-0 rounded-full object-cover" />
          ) : (
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
              <User className="h-3.5 w-3.5" />
            </span>
          )}
          <span className="min-w-0 leading-tight">
            <span className="block font-vt323 text-[10px] uppercase tracking-wider text-muted-foreground">
              Driven by
            </span>
            <span className="block truncate font-fredoka text-xs font-semibold text-foreground hover:text-primary">
              {r.user_name || "Anon"}
            </span>
          </span>
        </button>
        <span className="shrink-0 font-nunito text-[10px] text-muted-foreground">
          {formatWhen(r.driven_at || r.created_at)}
        </span>
      </div>
    </div>
  );
}

function ScanPopup({ point, detail }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const img = detail && (detail.sprite_image || detail.original_image);
  const mine = user && point.user_id && user.user_id === point.user_id;
  const openCard = () =>
    navigate(mine ? `/garage?focus=${point.id}` : `/feed?focus=${point.id}`);
  return (
    <div className="w-48">
      <button
        data-testid={`map-scan-open-${point.id}`}
        onClick={openCard}
        title={mine ? "View in your garage" : "View in Community"}
        className="block w-full text-left"
      >
        <div className="mb-2 h-28 w-full overflow-hidden rounded-lg border-2 border-border bg-muted">
          {img ? (
            <img src={img} alt="scan" className="h-full w-full object-cover" />
          ) : (
            <div className="flex h-full items-center justify-center">
              <Loader2 className="h-5 w-5 animate-spin text-primary" />
            </div>
          )}
        </div>
        <p className="font-fredoka text-sm font-semibold text-foreground hover:text-primary">
          {point.make} <span className="text-primary">{point.model}</span>
        </p>
      </button>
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

// Smoothly fly to the focused pin when arriving from a "View on map" link.
function FlyToFocus({ lat, lng, zoom }) {
  const map = useMap();
  useEffect(() => {
    if (lat == null || lng == null || Number.isNaN(lat) || Number.isNaN(lng)) return;
    const t = setTimeout(() => {
      try {
        map.flyTo([lat, lng], zoom, { duration: 1.5 });
      } catch {
        /* ignore */
      }
    }, 350);
    return () => clearTimeout(t);
  }, [map, lat, lng, zoom]);
  return null;
}

export default function MapPage() {
  const [points, setPoints] = useState(null);
  const [routes, setRoutes] = useState([]);
  const [details, setDetails] = useState({});
  const [showScans, setShowScans] = useState(true);
  const [showRoutes, setShowRoutes] = useState(true);
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const markerRefs = useRef({});
  const routeRefs = useRef({});

  const focusLat = parseFloat(searchParams.get("lat"));
  const focusLng = parseFloat(searchParams.get("lng"));
  const focusId = searchParams.get("id");
  const focusRid = searchParams.get("rid");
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
    api
      .get("/map/routes")
      .then(({ data }) => setRoutes(data))
      .catch(() => setRoutes([]));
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
  // Start wider when focusing so the flyTo zoom-in is visible.
  const zoom = hasFocus ? 6 : points && points.length ? 4 : 2;
  const flyZoom = focusRid ? 14 : 15;

  // Auto-open the popup for the focused scan when arriving from the feed.
  useEffect(() => {
    if (!hasFocus || !focusId || !points) return;
    const t = setTimeout(() => {
      const m = markerRefs.current[focusId];
      if (m) m.openPopup();
    }, 500);
    return () => clearTimeout(t);
  }, [hasFocus, focusId, points]);

  // Auto-open the popup for the focused route when arriving from a route card.
  useEffect(() => {
    if (!focusRid || !routes.length) return;
    const t = setTimeout(() => {
      const m = routeRefs.current[focusRid];
      if (m) m.openPopup();
    }, 500);
    return () => clearTimeout(t);
  }, [focusRid, routes]);

  return (
    <div data-testid="map-page">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <MapIcon className="h-5 w-5" />
          </span>
          <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Map
          </h1>
        </div>
      </div>
      <p className="mb-6 max-w-2xl font-nunito text-base text-muted-foreground">
        Every located scan and shared route, pinned across the globe. Round dots are spotted vehicles;
        square pins are driven routes — tap any pin to take a closer look.
      </p>
      <div className="mb-8 flex items-center gap-3 font-nunito text-xs">
        <button
          data-testid="map-filter-scans"
          onClick={() => setShowScans((v) => !v)}
          aria-pressed={showScans}
          className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-semibold transition-all duration-150 active:scale-95 ${
            showScans
              ? "border-primary/60 bg-primary/10 text-foreground"
              : "border-border bg-card text-muted-foreground opacity-70 hover:opacity-100"
          }`}
        >
          <span
            className="inline-block h-3 w-3 rounded-full border"
            style={{
              background: showScans ? "hsl(var(--primary))" : "transparent",
              borderColor: "hsl(var(--primary))",
            }}
          />
          Scans
        </button>
        <button
          data-testid="map-filter-routes"
          onClick={() => setShowRoutes((v) => !v)}
          aria-pressed={showRoutes}
          className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-semibold transition-all duration-150 active:scale-95 ${
            showRoutes
              ? "border-primary/60 bg-primary/10 text-foreground"
              : "border-border bg-card text-muted-foreground opacity-70 hover:opacity-100"
          }`}
        >
          <span
            className="inline-block h-3 w-3 rounded-sm border"
            style={{
              background: showRoutes ? "hsl(var(--route-pin))" : "transparent",
              borderColor: "hsl(var(--route-pin))",
            }}
          />
          Routes
        </button>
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
            {hasFocus && <FlyToFocus lat={focusLat} lng={focusLng} zoom={flyZoom} />}
            {showScans && points.map((p) => (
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
            {showRoutes && routes.map((r) => (
              <Marker
                key={`route-${r.id}`}
                position={[r.lat, r.lng]}
                icon={routeIcon()}
                ref={(m) => {
                  if (m) routeRefs.current[r.id] = m;
                }}
              >
                <Popup>
                  <RoutePopup r={r} />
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
