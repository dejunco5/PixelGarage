import { useState, useEffect, useCallback, useRef, useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Circle, Popup, useMap, useMapEvents } from "react-leaflet";
import { Map as MapIcon, Loader2, User, Route as RouteIcon, LocateFixed, CalendarDays, Landmark } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { carIcon, routeIcon, eventIcon, landmarkIcon, meIcon, clusterIcon, themeColor } from "@/lib/mapUtils";
import { ScanPopup, RoutePopup, EventPopup, LandmarkPopup } from "@/components/MapPopups";
import CommunityVehicleInfo from "@/components/CommunityVehicleInfo";
import RetroLoader from "@/components/RetroLoader";
import PageHeader from "@/components/PageHeader";
import FirstUseTip from "@/components/FirstUseTip";
import { TIPS } from "@/lib/tips";
import EmptyState from "@/components/EmptyState";
import { CreateButton } from "@/components/CreateMenu";
import { formatDistance } from "@/lib/routeUtils";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { useEventDrawer } from "@/context/EventDrawerContext";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";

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

// Reports the padded visible bounds + zoom after every pan/zoom (debounced) so pins load per viewport.
function ViewportWatcher({ onChange }) {
  const timer = useRef(null);
  const map = useMapEvents({ moveend: () => schedule() });
  function schedule() {
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      const b = map.getBounds().pad(0.25);
      onChange({
        w: b.getWest(), e: b.getEast(),
        s: Math.max(-90, b.getSouth()), n: Math.min(90, b.getNorth()),
        zoom: map.getZoom(),
      });
    }, 200);
  }
  useEffect(() => {
    schedule();
    return () => clearTimeout(timer.current);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- first load once the map exists
  return null;
}

// A server cluster (2+ items of any kinds): shows its count; tapping fits all its members on screen, zooming
// no further than the level where the cluster splits (server `expand_zoom`).
const CLUSTER_KIND = { scans: "scan", routes: "route", events: "event", landmarks: "landmark" };
function ClusterMarker({ c, testid }) {
  const map = useMap();
  const kinds = Object.keys(c.kinds || {});
  const kind = kinds.length === 1 ? CLUSTER_KIND[kinds[0]] : "mixed";
  const onClick = () => {
    const [s, w, n, e] = c.bounds;
    const bounds = [[s, w], [n, e]];
    const fit = map.getBoundsZoom(bounds, false, [48, 48]);
    const zoom = Math.max(map.getZoom() + 1, Math.min(fit, c.expand_zoom ?? 17));
    map.setView([(s + n) / 2, (w + e) / 2], zoom);
  };
  return (
    <Marker
      position={[c.lat, c.lng]}
      icon={clusterIcon(kind, c.count, testid)}
      eventHandlers={{ click: onClick }}
      keyboard
      title={`${c.count} pins — zoom in`}
      zIndexOffset={-100}
    />
  );
}

// Street level shows every pin; items saved at the very same spot are fanned out in a small ring around it so
// each one can be seen and tapped (the obscured-area circle stays on the true spot).
const FAN_PX = 22;
function fanOut(view) {
  const out = {};
  if (view.zoom == null || view.zoom < 17) return out;
  const groups = {};
  for (const [kind, list] of Object.entries(view.pins)) {
    for (const p of list) {
      const key = `${p.lat.toFixed(5)},${p.lng.toFixed(5)}`;
      (groups[key] = groups[key] || []).push(`${kind}:${p.id}`);
    }
  }
  const degPerPx = 360 / (256 * 2 ** view.zoom);
  for (const [key, ids] of Object.entries(groups)) {
    if (ids.length < 2) continue;
    const [lat, lng] = key.split(",").map(Number);
    const r = FAN_PX * Math.max(1, ids.length / 6);
    ids.forEach((id, i) => {
      const a = (2 * Math.PI * i) / ids.length - Math.PI / 2;
      out[id] = [lat - r * Math.sin(a) * degPerPx * Math.cos((lat * Math.PI) / 180), lng + r * Math.cos(a) * degPerPx];
    });
  }
  return out;
}

const NEAR_VAR = { scan: "--primary", route: "--route-pin", event: "--event-pin", landmark: "--secondary" };
const NO_VIEW = { pins: { scans: [], routes: [], events: [], landmarks: [] }, clusters: [] };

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
          : "Pins appear when you tag a location on a capture, share a public route, or host a meetup."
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
  const [home, setHome] = useState(null);
  const [view, setView] = useState(NO_VIEW);
  const [bounds, setBounds] = useState(null);
  const [details, setDetails] = useState({});
  const [paths, setPaths] = useState({});
  const [showScans, setShowScans] = useState(true);
  const [showRoutes, setShowRoutes] = useState(true);
  const [showEvents, setShowEvents] = useState(true);
  const [showLandmarks, setShowLandmarks] = useState(true);
  const [mineOnly, setMineOnly] = useState(false);
  const [me, setMe] = useState(null);
  const [nearest, setNearest] = useState([]);
  const [pendingOpen, setPendingOpen] = useState(null);
  const [locating, setLocating] = useState(false);
  const [flyTarget, setFlyTarget] = useState(null);
  const { user } = useAuth();
  const { settings } = useSettings();
  const { openEvent } = useEventDrawer();
  const { openLandmark } = useLandmarkDrawer();
  const { openRoute } = useRouteDrawer();
  const [vehicle, setVehicle] = useState(null);
  // Vehicles (yours or anyone's), routes and events all open their info page layered over the map.
  const openVehicle = (id) =>
    api.get(`/public/scan/${id}`).then(({ data }) => setVehicle(data)).catch(() => toast.error("Couldn't open that vehicle"));
  const [searchParams] = useSearchParams();
  const markerRefs = useRef({});
  const routeRefs = useRef({});
  const eventRefs = useRef({});
  const landmarkRefs = useRef({});
  const reqSeq = useRef(0);

  const focusLat = parseFloat(searchParams.get("lat"));
  const focusLng = parseFloat(searchParams.get("lng"));
  const focusId = searchParams.get("id");
  const focusRid = searchParams.get("rid");
  const focusEid = searchParams.get("eid");
  const focusLid = searchParams.get("lid");
  const hasFocus = !Number.isNaN(focusLat) && !Number.isNaN(focusLng);
  const myUid = user && !user.is_guest ? user.user_id : null;
  const mine = mineOnly && !!myUid;

  useEffect(() => {
    api
      .get("/map/home")
      .then(({ data }) => setHome(data))
      .catch(() => setHome({ center: null, has: {}, mine: null }));
  }, []);

  // Pins for the current viewport: clustered by the server at low zoom, individual pins up close.
  // Focused pins (from "View on map" links) always come back as pins so their popup can open.
  const layers = [showScans && "scans", showRoutes && "routes", showEvents && !mine && "events", showLandmarks && !mine && "landmarks"].filter(Boolean).join(",");
  useEffect(() => {
    if (!bounds) return;
    const seq = ++reqSeq.current;
    if (!layers) {
      setView(NO_VIEW);
      return;
    }
    const params = { ...bounds, layers, mine };
    if (focusId) params.focus_id = focusId;
    if (focusRid) params.focus_rid = focusRid;
    if (focusEid) params.focus_eid = focusEid;
    if (focusLid) params.focus_lid = focusLid;
    api
      .get("/map/view", { params })
      .then(({ data }) => {
        if (seq !== reqSeq.current) return;
        setView({ zoom: data.zoom, pins: { ...NO_VIEW.pins, ...(data.pins || {}) }, clusters: data.clusters || [] });
      })
      .catch(() => {});
  }, [bounds, layers, mine, focusId, focusRid, focusEid, focusLid]);

  // Reflect route deletions made from the drawer.
  useEffect(() => {
    const onDeleted = (e) => {
      const rid = e.detail?.id;
      if (!rid) return;
      setView((prev) => ({ ...prev, pins: { ...prev.pins, routes: prev.pins.routes.filter((x) => x.id !== rid) } }));
    };
    window.addEventListener("pg:route-deleted", onDeleted);
    return () => window.removeEventListener("pg:route-deleted", onDeleted);
  }, []);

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

  // A route pin's preview line loads when its popup opens (map payloads carry no GPS points).
  const loadPath = useCallback((id) => {
    setPaths((prev) => {
      if (prev[id]) return prev;
      api
        .get(`/map/route-path/${id}`)
        .then(({ data }) => setPaths((p) => ({ ...p, [id]: data.path || [] })))
        .catch(() => setPaths((p) => ({ ...p, [id]: [] })));
      return prev;
    });
  }, []);

  const center = hasFocus
    ? [focusLat, focusLng]
    : home?.center
    ? [home.center.lat, home.center.lng]
    : [20, 0];
  // Start wider when focusing so the flyTo zoom-in is visible.
  const zoom = hasFocus ? 6 : home?.center ? 4 : 2;
  const flyZoom = focusRid ? 14 : 15;

  const fan = useMemo(() => fanOut(view), [view]);
  const visScans = view.pins.scans;
  const visRoutes = view.pins.routes;
  const visEvents = mine ? [] : view.pins.events;
  const visLandmarks = mine ? [] : view.pins.landmarks;

  // Auto-open the popup for the focused pin when arriving from a "View on map" link.
  const focusRef = focusId ? markerRefs : focusRid ? routeRefs : focusEid ? eventRefs : focusLid ? landmarkRefs : null;
  const focusKey = focusId || focusRid || focusEid || focusLid;
  const focusLoaded = !!focusKey && [...visScans, ...visRoutes, ...visEvents, ...visLandmarks].some((x) => x.id === focusKey);
  useEffect(() => {
    if (!focusLoaded || !focusRef) return;
    const t = setTimeout(() => {
      const m = focusRef.current[focusKey];
      if (m) m.openPopup();
    }, 500);
    return () => clearTimeout(t);
  }, [focusLoaded]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when the focused pin first arrives

  // Near-me list item: fly in close enough that pins are unclustered, then open its popup once it loads.
  useEffect(() => {
    if (!pendingOpen) return;
    const refs = { scan: markerRefs, route: routeRefs, event: eventRefs, landmark: landmarkRefs }[pendingOpen.kind];
    const m = refs.current[pendingOpen.id];
    if (m) {
      m.openPopup();
      setPendingOpen(null);
    }
  }, [view, pendingOpen]);

  useEffect(() => {
    if (!me) {
      setNearest([]);
      return;
    }
    const near = [showScans && "scans", showRoutes && "routes", showEvents && !mine && "events", showLandmarks && !mine && "landmarks"].filter(Boolean).join(",");
    if (!near) {
      setNearest([]);
      return;
    }
    api
      .get("/map/nearest", { params: { lat: me.lat, lng: me.lng, layers: near, mine } })
      .then(({ data }) => setNearest(Array.isArray(data) ? data : []))
      .catch(() => setNearest([]));
  }, [me, showScans, showRoutes, showEvents, showLandmarks, mine]);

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

  // The empty state is about the whole map (any pins at all), not the current viewport.
  const has = (mine ? home?.mine : home?.has) || {};
  const mapEmpty = home !== null && !has.scans && !has.routes && !(mine ? false : has.events || has.landmarks);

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

  const flyToItem = (it) => {
    setFlyTarget({ lat: it.lat, lng: it.lng, zoom: 17 });
    setPendingOpen({ kind: it.kind, id: it.id });
  };

  return (
    <div data-testid="map-page">
      <PageHeader
        icon={MapIcon}
        title="Map"
        subtitle="Every located spot, route, event and landmark, pinned across the globe — tap any pin to explore."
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
          className="inline-flex max-w-full items-center gap-1 overflow-x-auto overscroll-x-contain touch-pan-x rounded-2xl border-2 border-border bg-card p-1 font-fredoka text-body [scrollbar-width:none] [&::-webkit-scrollbar]:hidden [&>button]:shrink-0 [&>button]:whitespace-nowrap">
        <button
          data-testid="map-filter-scans"
          onClick={() => setShowScans((v) => !v)}
          aria-pressed={showScans}
          className={`pill-cozy${showScans ? " is-on" : ""}`}
        >
          <span
            className="inline-block h-3.5 w-3.5 rounded-full border"
            style={{
              background: showScans ? "hsl(var(--primary))" : "transparent",
              borderColor: "hsl(var(--primary))",
            }}
          />
          Captures
        </button>
        <button
          data-testid="map-filter-routes"
          onClick={() => setShowRoutes((v) => !v)}
          aria-pressed={showRoutes}
          className={`pill-cozy${showRoutes ? " is-on" : ""}`}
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
          className={`pill-cozy${showEvents ? " is-on" : ""}`}
        >
          <span
            className="inline-block h-3.5 w-3.5 rotate-45 rounded-[2px] border"
            style={{
              background: showEvents ? "hsl(var(--event-pin))" : "transparent",
              borderColor: "hsl(var(--event-pin))",
            }}
          />
          Events
        </button>
        <button
          data-testid="map-filter-landmarks"
          onClick={() => setShowLandmarks((v) => !v)}
          aria-pressed={showLandmarks}
          className={`pill-cozy${showLandmarks ? " is-on" : ""}`}
        >
          <span
            className="inline-block h-3.5 w-3.5 -rotate-45 rounded-[50%_50%_50%_0] border"
            style={{
              background: showLandmarks ? "hsl(var(--secondary))" : "transparent",
              borderColor: "hsl(var(--secondary))",
            }}
          />
          Landmarks
        </button>
        {myUid && (
          <button
            data-testid="map-filter-mine"
            onClick={() => setMineOnly((v) => !v)}
            aria-pressed={mineOnly}
            className={`pill-cozy${mineOnly ? " is-on" : ""}`}
          >
            <User className="icon-sm" />
            Mine
          </button>
        )}
        <button
          data-testid="map-near-me"
          onClick={goNearMe}
          disabled={locating}
          className={`pill-cozy disabled:opacity-60${me ? " is-on" : ""}`}
        >
          {locating ? <Loader2 className="icon-sm animate-spin" /> : <LocateFixed className="icon-sm" />}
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

      {home === null ? (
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
            <ViewportWatcher onChange={setBounds} />
            {me && (
              <Marker position={[me.lat, me.lng]} icon={meIcon()}>
                <Popup>
                  <div className="w-40 text-center font-fredoka text-body font-semibold text-foreground">
                    You are here
                    {me.source === "home" && (
                      <span className="mt-0.5 block font-nunito text-detail font-normal text-muted-foreground">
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
                position={fan[`scans:${p.id}`] || [p.lat, p.lng]}
                icon={carIcon(p.location_precision === "obscured")}
                ref={(m) => {
                  if (m) markerRefs.current[p.id] = m;
                }}
                eventHandlers={{ popupopen: () => loadDetail(p.id) }}
              >
                <Popup>
                  <ScanPopup point={p} detail={details[p.id]} onOpen={openVehicle} />
                </Popup>
              </Marker>
            ))}
            {view.clusters.map((c, i) => (
              <ClusterMarker key={`cluster-${c.lat}-${c.lng}-${c.count}`} c={c} testid={`map-cluster-${i}`} />
            ))}
            {showRoutes && visRoutes.map((r) => (
              <Marker
                key={`route-${r.id}`}
                position={fan[`routes:${r.id}`] || [r.lat, r.lng]}
                icon={routeIcon()}
                ref={(m) => {
                  if (m) routeRefs.current[r.id] = m;
                }}
                eventHandlers={{ popupopen: () => loadPath(r.id) }}
              >
                <Popup>
                  <RoutePopup r={{ ...r, path: paths[r.id] }} onOpen={(id) => openRoute(id)} />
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
                position={fan[`events:${e.id}`] || [e.lat, e.lng]}
                icon={eventIcon()}
                ref={(m) => {
                  if (m) eventRefs.current[e.id] = m;
                }}
              >
                <Popup>
                  <EventPopup ev={e} onOpen={(id) => openEvent(id)} />
                </Popup>
              </Marker>
            ))}
            {showLandmarks && visLandmarks.map((l) => (
              <Marker
                key={`landmark-${l.id}`}
                position={fan[`landmarks:${l.id}`] || [l.lat, l.lng]}
                icon={landmarkIcon()}
                ref={(m) => {
                  if (m) landmarkRefs.current[l.id] = m;
                }}
              >
                <Popup>
                  <LandmarkPopup lm={l} onOpen={(id) => openLandmark(id)} />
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
            <LocateFixed className="icon-md text-muted-foreground" />
            <span className="font-fredoka text-sub font-bold text-foreground">Nearest to you</span>
          </div>
          {nearest.length === 0 ? (
            <p className="font-nunito text-body text-muted-foreground">
              Nothing to show — try enabling the Captures or Routes filters above.
            </p>
          ) : (
            <ul className="flex flex-col gap-2">
              {nearest.map((it) => (
                <li key={`${it.kind}-${it.id}`}>
                  <button
                    data-testid={`near-me-item-${it.id}`}
                    onClick={() => flyToItem(it)}
                    className="tap-surface flex w-full items-center gap-3 rounded-xl border-2 border-border bg-card px-3 py-2 text-left transition-transform duration-150 hover:-translate-y-0.5 hover:bg-muted"
                  >
                    <span
                      className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg"
                      style={{
                        background: `hsl(var(${NEAR_VAR[it.kind]}) / 0.18)`,
                        color: `hsl(var(${NEAR_VAR[it.kind]}))`,
                      }}
                    >
                      {it.kind === "scan" ? <MapIcon className="icon-md" /> : it.kind === "route" ? <RouteIcon className="icon-md" /> : it.kind === "landmark" ? <Landmark className="icon-md" /> : <CalendarDays className="icon-md" />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-data text-fine text-muted-foreground">
                        {{ scan: "Capture", route: "Route", event: "Event", landmark: "Landmark" }[it.kind]}
                      </span>
                      <span className="block truncate font-fredoka text-body font-semibold text-foreground">
                        {it.label}
                      </span>
                    </span>
                    <span className="shrink-0 font-fredoka text-body font-bold text-primary">
                      {formatDistance(it.dist)}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {vehicle && <CommunityVehicleInfo item={vehicle} onClose={() => setVehicle(null)} onDeleted={() => setVehicle(null)} />}
    </div>
  );
}
