import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Circle, Popup, useMap } from "react-leaflet";
import { Map as MapIcon, Loader2, User, Route as RouteIcon, Clock, LocateFixed, Flame, Heart, CalendarDays, MapPin, Repeat } from "lucide-react";
import { toast } from "sonner";
import api, { mediaUrl } from "@/lib/api";
import { carIcon, routeIcon, eventIcon, meIcon, haversineKm, themeColor } from "@/lib/mapUtils";
import RelativeDate from "@/components/RelativeDate";
import RoutePreview from "@/components/RoutePreview";
import RetroLoader from "@/components/RetroLoader";
import PageHeader from "@/components/PageHeader";
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";
import EmptyState from "@/components/EmptyState";
import { CreateButton } from "@/components/CreateMenu";
import { Skeleton } from "@/components/Skeleton";
import { formatDistance, formatDuration, formatTemp, weatherIcon } from "@/lib/routeUtils";
import { eventWhenLong } from "@/lib/eventUtils";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { useEventDrawer } from "@/context/EventDrawerContext";
import { RANK_STYLE } from "@/lib/tier";
import { FRAME_CLASS } from "@/lib/frames";
import MostLovedRoutes from "@/components/MostLovedRoutes";

function RoutePopup({ r }) {
  const navigate = useNavigate();
  const { openRoute } = useRouteDrawer();
  const WeatherIcon = weatherIcon(r.weather?.icon);
  return (
    <div
      data-testid={`map-route-card-${r.id}`}
      role="button"
      tabIndex={0}
      onClick={() => openRoute(r.id, { from: "/feed?tab=routes" })}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openRoute(r.id, { from: "/feed?tab=routes" });
        }
      }}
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
      <p className="mt-0.5 flex items-center gap-2 font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
        <RouteIcon className="h-3 w-3 text-primary" /> {formatDistance(r.distance_km)}
        {r.duration_sec != null && (
          <>
            <Clock className="h-3 w-3" /> {formatDuration(r.duration_sec)}
          </>
        )}
      </p>
      {r.weather?.temp_c != null && (
        <p className="mt-0.5 flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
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
            <img src={mediaUrl(r.user_picture)} alt="driver" className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[r.user_avatar_frame] || ""}`} />
          ) : (
            <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[r.user_avatar_frame] || ""}`}>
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
        <RelativeDate
          iso={r.driven_at || r.created_at}
          dateOnly
          testid={`map-route-date-${r.id}`}
          className="shrink-0 font-nunito text-[10px] text-muted-foreground hover:text-foreground"
        />
      </div>
    </div>
  );
}

function ScanPopup({ point, detail }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const img = mediaUrl(detail && (detail.sprite_image || detail.original_image));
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
            <Skeleton className="h-full w-full rounded-none" />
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
              src={mediaUrl(point.user_picture)}
              alt="driver"
              className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[point.user_avatar_frame] || ""}`}
            />
          ) : (
            <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[point.user_avatar_frame] || ""}`}>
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
        <RelativeDate
          iso={point.spotted_at || point.created_at}
          testid={`map-scan-date-${point.id}`}
          className="shrink-0 font-nunito text-[10px] text-muted-foreground hover:text-foreground"
        />
      </div>
    </div>
  );
}

function EventPopup({ ev, onOpen }) {
  return (
    <div
      data-testid={`map-event-card-${ev.id}`}
      role="button"
      tabIndex={0}
      onClick={() => onOpen(ev.id)}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onOpen(ev.id);
        }
      }}
      className="w-52 cursor-pointer"
    >
      <div className="flex items-center gap-1.5">
        <span className="inline-block h-3 w-3 rotate-45 rounded-[2px]" style={{ background: "hsl(var(--event-pin))" }} />
        <span className="font-vt323 text-[11px] uppercase tracking-[0.15em]" style={{ color: "hsl(var(--event-pin))" }}>{ev.type}</span>
        {ev.recurrence && ev.recurrence !== "none" && (
          <Repeat className="h-3 w-3 text-primary" />
        )}
        {ev.is_happening && (
          <span data-testid={`map-event-live-${ev.id}`} className="chip ml-auto !py-0 text-[10px] text-primary">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary opacity-75" />
              <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-primary" />
            </span>
            Live
          </span>
        )}
      </div>
      <p className="mt-1 font-fredoka text-sm font-bold leading-tight text-foreground hover:text-primary">{ev.title}</p>
      <p className="mt-1 flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
        <CalendarDays className="h-3 w-3 shrink-0 text-primary" />
        <span data-testid={`map-event-when-${ev.id}`}>{eventWhenLong(ev.start_at, ev.end_at, ev.event_tz)}</span>
      </p>
      {ev.place && (
        <p data-testid={`map-event-place-${ev.id}`} className="mt-1 flex items-center gap-1.5 truncate font-nunito text-xs text-muted-foreground">
          <MapPin className="h-3 w-3 shrink-0 text-primary" /> {ev.precision === "obscured" ? "Near " : ""}{ev.place}
        </p>
      )}
      <span className="mt-2 inline-flex items-center gap-1 font-fredoka text-xs font-semibold text-primary">
        <MapPin className="h-3 w-3" /> View details
      </span>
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

// Interactive fly target (Near Me + nearest-list clicks). Fires on every change.
function FlyTo({ target }) {
  const map = useMap();
  useEffect(() => {
    if (!target) return;
    try {
      map.flyTo([target.lat, target.lng], target.zoom, { duration: 1.2 });
    } catch {
      /* ignore */
    }
  }, [map, target]);
  return null;
}

// Leaflet must re-measure when the container height changes (taller while empty on phones).
function ResizeOn({ value }) {
  const map = useMap();
  useEffect(() => { map.invalidateSize(); }, [map, value]);
  return null;
}

function MapEmptyState({ guest, testid }) {
  return (
    <EmptyState
      testid={testid}
      variant="filtered"
      compactOnPhone
      title="No pins on the map yet"
      description={
        guest
          ? "Sign up and tag a location when you scan to drop the very first pin here."
          : "Pins appear when you tag a location on a scan, share a public route, or host a meetup."
      }
    >
      {!guest && (
        <div className="flex flex-col items-center gap-3">
          <CreateButton id="vehicle" testid={`${testid}-create`} compact />
          <div className="flex items-center justify-center gap-2">
            <CreateButton id="route" testid={`${testid}-create-route`} highlight={false} compact />
            <CreateButton id="event" testid={`${testid}-create-event`} highlight={false} compact />
          </div>
        </div>
      )}
    </EmptyState>
  );
}

export default function MapPage() {
  const [points, setPoints] = useState(null);
  const [routes, setRoutes] = useState([]);
  const [events, setEvents] = useState([]);
  const [trending, setTrending] = useState([]);
  const [details, setDetails] = useState({});
  const [showScans, setShowScans] = useState(true);
  const [showRoutes, setShowRoutes] = useState(true);
  const [showEvents, setShowEvents] = useState(true);
  const [mineOnly, setMineOnly] = useState(false);
  const [me, setMe] = useState(null);
  const [locating, setLocating] = useState(false);
  const [flyTarget, setFlyTarget] = useState(null);
  const { setUser, user } = useAuth();
  const { settings } = useSettings();
  const { openRoute } = useRouteDrawer();
  const { openEvent } = useEventDrawer();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const markerRefs = useRef({});
  const routeRefs = useRef({});
  const eventRefs = useRef({});
  const boardRef = useRef(null);
  const [flashTrendId, setFlashTrendId] = useState(null);

  const focusLat = parseFloat(searchParams.get("lat"));
  const focusLng = parseFloat(searchParams.get("lng"));
  const focusId = searchParams.get("id");
  const focusRid = searchParams.get("rid");
  const focusEid = searchParams.get("eid");
  const hasFocus = !Number.isNaN(focusLat) && !Number.isNaN(focusLng);

  useEffect(() => {
    api
      .get("/map/points")
      .then(({ data }) => setPoints(data))
      .catch(() => {
        setPoints([]);
      });
    api
      .get(focusRid ? `/map/routes?focus=${encodeURIComponent(focusRid)}` : "/map/routes")
      .then(({ data }) => setRoutes(data))
      .catch(() => setRoutes([]));
    api
      .get("/events/map")
      .then(({ data }) => setEvents(Array.isArray(data) ? data : []))
      .catch(() => setEvents([]));
    api
      .get("/routes/trending")
      .then(({ data }) => setTrending(data?.routes || []))
      .catch(() => setTrending([]));
  }, [navigate, setUser]); // eslint-disable-line react-hooks/exhaustive-deps -- load once; focusRid only adds the owner's private route

  // Reflect route deletions made from the drawer.
  useEffect(() => {
    const onDeleted = (e) => {
      const rid = e.detail?.id;
      if (!rid) return;
      setRoutes((prev) => prev.filter((x) => x.id !== rid));
      setTrending((prev) => prev.filter((x) => x.id !== rid));
    };
    window.addEventListener("pg:route-deleted", onDeleted);
    return () => window.removeEventListener("pg:route-deleted", onDeleted);
  }, []);

  // Scroll to + flash a specific trending row when arriving via ?trending=<id>.
  useEffect(() => {
    const tid = searchParams.get("trending");
    if (!tid || !trending.length || !trending.some((t) => t.id === tid)) return;
    boardRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    setFlashTrendId(tid);
    const t = setTimeout(() => setFlashTrendId(null), 2600);
    return () => clearTimeout(t);
  }, [searchParams, trending]);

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

  // Auto-open the popup for the focused event when arriving from an event.
  useEffect(() => {
    if (!focusEid || !events.length) return;
    const t = setTimeout(() => {
      const m = eventRefs.current[focusEid];
      if (m) m.openPopup();
    }, 500);
    return () => clearTimeout(t);
  }, [focusEid, events]);

  const goNearMe = useCallback(() => {
    // Deselect: clear the "you are here" state, hide the nearest list, zoom out.
    if (me) {
      setMe(null);
      setFlyTarget({ lat: 20, lng: 0, zoom: 2, _t: Date.now() });
      return;
    }
    if (!settings.locationEnabled) {
      toast.info("Turn on location features in Settings to use Near Me.");
      return;
    }
    const fallbackHome = () => {
      const h = user?.home_location;
      if (h && h.lat != null && h.lng != null) {
        setMe({ lat: h.lat, lng: h.lng, source: "home" });
        setFlyTarget({ lat: h.lat, lng: h.lng, zoom: 11 });
        toast.info("Using your saved home location.");
      } else {
        toast.error("Location unavailable — allow location access, or set a home location on your profile.");
      }
    };
    if (!navigator.geolocation) return fallbackHome();
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        const loc = { lat: pos.coords.latitude, lng: pos.coords.longitude, source: "gps" };
        setMe(loc);
        setFlyTarget({ lat: loc.lat, lng: loc.lng, zoom: 11 });
      },
      () => {
        setLocating(false);
        fallbackHome();
      },
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
    );
  }, [me, settings.locationEnabled, user]);

  // "Mine" filter: restrict pins to the current user's own content. Events carry
  // no owner, so none are "mine" — they're hidden while Mine is active. The per-
  // type toggles (Scans/Routes/Events) still narrow further on top of this.
  const myUid = user && !user.is_guest ? user.user_id : null;
  const visScans = mineOnly && myUid ? (points || []).filter((p) => p.user_id === myUid) : (points || []);
  const visRoutes = mineOnly && myUid ? routes.filter((r) => r.user_id === myUid) : routes;
  const visEvents = mineOnly ? [] : events;
  const mapEmpty = points !== null && visScans.length === 0 && visRoutes.length === 0 && visEvents.length === 0;

  // Right-edge fade hint for the horizontally-scrollable filter row (mirrors the
  // community view toggle). Shown while there's more to scroll to the right.
  const filterRowRef = useRef(null);
  const [filterFade, setFilterFade] = useState(false);
  const updateFilterFade = useCallback(() => {
    const el = filterRowRef.current;
    if (!el) return;
    setFilterFade(el.scrollWidth - el.clientWidth - el.scrollLeft > 8);
  }, []);
  useEffect(() => {
    updateFilterFade();
    window.addEventListener("resize", updateFilterFade);
    return () => window.removeEventListener("resize", updateFilterFade);
  }, [updateFilterFade, myUid]);

  const nearest = me
    ? [
        ...(showScans ? visScans.map((p) => ({ kind: "scan", id: p.id, lat: p.lat, lng: p.lng, label: `${p.make || ""} ${p.model || ""}`.trim() || "Vehicle" })) : []),
        ...(showRoutes ? visRoutes.map((r) => ({ kind: "route", id: r.id, lat: r.lat, lng: r.lng, label: r.name || "Route" })) : []),
        ...(showEvents ? visEvents.map((e) => ({ kind: "event", id: e.id, lat: e.lat, lng: e.lng, label: e.title || "Event" })) : []),
      ]
        .map((it) => ({ ...it, dist: haversineKm(me, it) }))
        .sort((a, b) => a.dist - b.dist)
        .slice(0, 6)
    : [];

  const flyToItem = (it) => {
    setFlyTarget({ lat: it.lat, lng: it.lng, zoom: 14 });
    setTimeout(() => {
      const m = it.kind === "scan" ? markerRefs.current[it.id] : it.kind === "route" ? routeRefs.current[it.id] : eventRefs.current[it.id];
      if (m) m.openPopup();
    }, 700);
  };

  return (
    <div data-testid="map-page">
      <PageHeader
        icon={MapIcon}
        title="Map"
        subtitle="Every located spot, route and event, pinned across the globe — tap any pin to explore."
        testid="map-header"
      />
      <FirstUseTip id="map" {...TIPS.map} className="mb-4 max-w-2xl" />
      <div
        data-testid="map-sticky-controls"
        className="sticky top-[var(--app-header-h)] z-30 -mx-4 mb-8 border-b-2 border-border/60 bg-background/95 px-4 py-3 backdrop-blur-md sm:-mx-8 sm:px-8"
      >
        <div className="relative inline-block max-w-full">
        <div
          ref={filterRowRef}
          onScroll={updateFilterFade}
          data-testid="map-filter-row"
          className="inline-flex max-w-full items-center gap-1 overflow-x-auto overscroll-x-contain touch-pan-x rounded-2xl border-2 border-border bg-card p-1 font-fredoka text-sm [scrollbar-width:none] [&::-webkit-scrollbar]:hidden [&>button]:shrink-0 [&>button]:whitespace-nowrap">
        <button
          data-testid="map-filter-scans"
          onClick={() => setShowScans((v) => !v)}
          aria-pressed={showScans}
          className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 font-semibold transition-colors duration-150 ${
            showScans
              ? "bg-primary/10 text-foreground"
              : "text-muted-foreground hover:bg-muted hover:text-foreground"
          }`}
        >
          <span
            className="inline-block h-3.5 w-3.5 rounded-full border"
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
          className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 font-semibold transition-colors duration-150 ${
            showRoutes
              ? "bg-primary/10 text-foreground"
              : "text-muted-foreground hover:bg-muted hover:text-foreground"
          }`}
        >
          <span
            className="inline-block h-3.5 w-3.5 rounded-[3px] border"
            style={{
              background: showRoutes ? "hsl(var(--route-pin))" : "transparent",
              borderColor: "hsl(var(--route-pin))",
            }}
          />
          Routes
        </button>
        <button
          data-testid="map-filter-events"
          onClick={() => setShowEvents((v) => !v)}
          aria-pressed={showEvents}
          className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 font-semibold transition-colors duration-150 ${
            showEvents
              ? "bg-primary/10 text-foreground"
              : "text-muted-foreground hover:bg-muted hover:text-foreground"
          }`}
        >
          <span
            className="inline-block h-3 w-3 rotate-45 rounded-[2px] border"
            style={{
              background: showEvents ? "hsl(var(--event-pin))" : "transparent",
              borderColor: "hsl(var(--event-pin))",
            }}
          />
          Events
        </button>
        {myUid && (
          <button
            data-testid="map-filter-mine"
            onClick={() => setMineOnly((v) => !v)}
            aria-pressed={mineOnly}
            className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 font-semibold transition-colors duration-150 ${
              mineOnly
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:bg-muted hover:text-foreground"
            }`}
          >
            <User className="h-3.5 w-3.5" />
            Mine
          </button>
        )}
        <button
          data-testid="map-near-me"
          onClick={goNearMe}
          disabled={locating}
          className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 font-semibold transition-colors duration-150 disabled:opacity-60 ${
            me
              ? "bg-primary text-primary-foreground"
              : "text-muted-foreground hover:bg-muted hover:text-foreground"
          }`}
        >
          {locating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <LocateFixed className="h-3.5 w-3.5" />}
          Near me
        </button>
        </div>
        <div
          aria-hidden
          data-testid="map-filter-scroll-hint"
          className={`pointer-events-none absolute inset-y-0 right-0 w-14 rounded-r-2xl bg-gradient-to-l from-card via-card/70 to-transparent transition-opacity duration-200 ${filterFade ? "opacity-100" : "opacity-0"}`}
        />
        </div>
      </div>

      {trending.length > 0 && (
        <div
          ref={boardRef}
          data-testid="trending-routes-board"
          className="mb-6 scroll-mt-24 rounded-2xl border-2 border-[hsl(var(--route-pin))]/50 bg-[hsl(var(--route-pin))]/10 p-4"
        >
          <div className="mb-3 flex items-center gap-2">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[hsl(var(--route-pin))]/20 text-[hsl(var(--route-pin))]">
              <Flame className="h-4 w-4" />
            </span>
            <p className="font-vt323 text-[11px] uppercase tracking-widest text-[hsl(var(--route-pin))]">
              Trending routes{trending[0]?.this_week ? " · this week" : ""}
            </p>
          </div>
          <ol className="flex flex-col gap-2">
            {trending.map((t, i) => (
              <li key={t.id}>
                <button
                  data-testid={`trending-route-${i}`}
                  onClick={() => openRoute(t.id, { from: "/map" })}
                  className={`flex w-full items-center gap-3 rounded-xl border-2 bg-card p-2.5 text-left transition-all duration-300 hover:-translate-y-0.5 ${
                    flashTrendId === t.id
                      ? "border-[hsl(var(--route-pin))] ring-4 ring-[hsl(var(--route-pin))]/40"
                      : "border-border"
                  }`}
                >
                  <span
                    className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 font-fredoka text-xs font-bold ${
                      RANK_STYLE[i] || "border-border bg-muted text-muted-foreground"
                    }`}
                  >
                    {i + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-fredoka text-sm font-bold text-foreground">
                      {t.name || "Untitled route"}
                    </p>
                    <p className="truncate font-nunito text-xs text-muted-foreground">
                      by {t.user_name || "Anon"}
                      {t.distance_km ? ` · ${formatDistance(t.distance_km)}` : ""}
                    </p>
                  </div>
                  <span className="flex shrink-0 items-center gap-1 rounded-full bg-muted px-2.5 py-1 font-fredoka text-sm font-bold text-foreground">
                    <Heart className="h-4 w-4 text-destructive" /> {t.reactions}
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </div>
      )}

      {points === null ? (
        <div className="flex justify-center py-20">
          <RetroLoader label="Loading map" size="lg" />
        </div>
      ) : (
        <div className="card-cozy relative isolate overflow-hidden p-0">
          <MapContainer
            center={center}
            zoom={zoom}
            className={`w-full sm:h-[68vh] ${mapEmpty ? "h-[max(45vh,400px)]" : "h-[45vh]"}`}
            scrollWheelZoom
          >
            <TileLayer
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              attribution="&copy; OpenStreetMap"
            />
            {hasFocus && <FlyToFocus lat={focusLat} lng={focusLng} zoom={flyZoom} />}
            <FlyTo target={flyTarget} />
            <ResizeOn value={mapEmpty} />
            {me && (
              <Marker position={[me.lat, me.lng]} icon={meIcon()}>
                <Popup>
                  <div className="w-40 text-center font-fredoka text-sm font-semibold text-foreground">
                    You are here
                    {me.source === "home" && (
                      <span className="mt-0.5 block font-nunito text-xs font-normal text-muted-foreground">
                        (saved home location)
                      </span>
                    )}
                  </div>
                </Popup>
              </Marker>
            )}
            {showScans && visScans.map((p) => (
              p.location_precision === "obscured" ? (
                <Circle
                  key={`scan-fuzz-${p.id}`}
                  center={[p.lat, p.lng]}
                  radius={500}
                  pathOptions={(() => { const c = themeColor("--primary"); return { color: c, fillColor: c, fillOpacity: 0.12, weight: 2, dashArray: "4 4" }; })()}
                />
              ) : null
            ))}
            {showScans && visScans.map((p) => (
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
            {showRoutes && visRoutes.map((r) => (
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
            {showEvents && visEvents.map((e) => (
              e.precision === "obscured" ? (
                <Circle
                  key={`event-fuzz-${e.id}`}
                  center={[e.lat, e.lng]}
                  radius={500}
                  pathOptions={(() => { const c = themeColor("--event-pin"); return { color: c, fillColor: c, fillOpacity: 0.12, weight: 2, dashArray: "4 4" }; })()}
                />
              ) : null
            ))}
            {showEvents && visEvents.map((e) => (
              <Marker
                key={`event-${e.id}`}
                position={[e.lat, e.lng]}
                icon={eventIcon()}
                ref={(m) => {
                  if (m) eventRefs.current[e.id] = m;
                }}
              >
                <Popup>
                  <EventPopup ev={e} onOpen={(id) => openEvent(id, { from: "/map" })} />
                </Popup>
              </Marker>
            ))}
          </MapContainer>
          {mapEmpty && (
            <div className="pointer-events-none absolute inset-0 z-[400] flex items-center justify-center px-4">
              <div className="pointer-events-auto w-full max-w-sm">
                <MapEmptyState guest={user?.is_guest} testid="map-empty" />
              </div>
            </div>
          )}
        </div>
      )}

      {me && (
        <div data-testid="near-me-panel" className="card-cozy mt-4 p-4">
          <div className="mb-3 flex items-center gap-2">
            <LocateFixed className="h-4 w-4 text-primary" />
            <span className="font-fredoka text-base font-bold text-foreground">Nearest to you</span>
          </div>
          {nearest.length === 0 ? (
            <p className="font-nunito text-sm text-muted-foreground">
              Nothing to show — try enabling the Scans or Routes filters above.
            </p>
          ) : (
            <ul className="flex flex-col gap-2">
              {nearest.map((it) => (
                <li key={`${it.kind}-${it.id}`}>
                  <button
                    data-testid={`near-me-item-${it.id}`}
                    onClick={() => flyToItem(it)}
                    className="flex w-full items-center gap-3 rounded-xl border-2 border-border bg-card px-3 py-2 text-left transition-transform duration-150 hover:-translate-y-0.5 hover:bg-muted"
                  >
                    <span
                      className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg"
                      style={{
                        background: it.kind === "scan" ? "hsl(var(--primary) / 0.15)" : it.kind === "route" ? "hsl(var(--route-pin) / 0.18)" : "hsl(var(--event-pin) / 0.18)",
                        color: it.kind === "scan" ? "hsl(var(--primary))" : it.kind === "route" ? "hsl(var(--route-pin))" : "hsl(var(--event-pin))",
                      }}
                    >
                      {it.kind === "scan" ? <MapIcon className="h-4 w-4" /> : it.kind === "route" ? <RouteIcon className="h-4 w-4" /> : <CalendarDays className="h-4 w-4" />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground">
                        {it.kind === "scan" ? "Scan" : it.kind === "route" ? "Route" : "Event"}
                      </span>
                      <span className="block truncate font-fredoka text-sm font-semibold text-foreground">
                        {it.label}
                      </span>
                    </span>
                    <span className="shrink-0 font-fredoka text-sm font-bold text-primary">
                      {formatDistance(it.dist)}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      <MostLovedRoutes />
    </div>
  );
}
