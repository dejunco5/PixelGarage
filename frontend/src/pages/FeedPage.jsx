import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { MapContainer, TileLayer, Marker, useMap } from "react-leaflet";
import {
  Rss, Loader2, User, Users, MapPin, Compass, Sparkles, LocateFixed,
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers,
  Radio, MousePointerClick, Upload,
} from "lucide-react";
import api from "@/lib/api";
import CardMediaToggle from "@/components/CardMediaToggle";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import CategoryToggle from "@/components/CategoryToggle";
import CommunityPanel from "@/components/CommunityPanel";
import RoutesGrid from "@/components/RoutesGrid";
import ReactionBar from "@/components/ReactionBar";
import AdSlot from "@/components/AdSlot";
import { ROUTE_TAGS } from "@/lib/routeTags";
import { formatWhen, carIcon, formatColorLivery } from "@/lib/mapUtils";
import { traitLabel } from "@/lib/vehicleTraits";
import { paintParams, paintOptions, paintActive } from "@/lib/paintFilter";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";

const PAGE = 24;

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Truck, Bus, Van: Caravan, Airplane: Plane,
  Helicopter: Plane, Train: TrainFront, Boat: Ship, Tractor, Other: Layers,
};

const FEED_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "make", label: "Make A–Z" },
  { id: "nearest", label: "Nearest me", Icon: LocateFixed },
];

const ROUTE_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "longest", label: "Longest" },
  { id: "shortest", label: "Shortest" },
  { id: "nearest", label: "Nearest me", Icon: LocateFixed },
];

const ROUTE_SOURCES = [
  { id: "all", label: "All" },
  { id: "live", label: "Live", Icon: Radio },
  { id: "manual", label: "Drawn", Icon: MousePointerClick },
  { id: "gpx", label: "GPX", Icon: Upload },
];

const ROUTE_VIBES = [{ id: "all", label: "Any vibe" }, ...ROUTE_TAGS];

// Refresh Leaflet's size once the flipped face becomes visible.
function InvalidateSize() {
  const map = useMap();
  useEffect(() => {
    const t = setTimeout(() => map.invalidateSize(), 250);
    return () => clearTimeout(t);
  }, [map]);
  return null;
}

// Trim a description to whole sentences that fit within maxChars (keeps full
// sentences instead of clamping mid-word). Falls back to a word-boundary cut.
function shortenToSentences(text, maxChars = 150) {
  if (!text) return text;
  const t = String(text).trim();
  if (t.length <= maxChars) return t;
  const parts = t.match(/[^.!?]+[.!?]+|\s*[^.!?]+$/g) || [t];
  let out = "";
  for (const p of parts) {
    if ((out + p).trim().length > maxChars) break;
    out += p;
  }
  out = out.trim();
  if (!out) out = t.slice(0, maxChars).replace(/\s+\S*$/, "") + "…";
  return out;
}

function FeedCard({ item, hint = false }) {
  const navigate = useNavigate();
  const { settings } = useSettings();
  const hasSprite = Boolean(item.sprite_image);
  const [mode, setMode] = useState(
    hasSprite && settings.defaultMedia === "sprite" ? "sprite" : "photo"
  );
  const [flipped, setFlipped] = useState(false);
  const [overlayVisible, setOverlayVisible] = useState(true);
  const [place, setPlace] = useState(null);
  const [tilt, setTilt] = useState(hint);
  const descRef = useRef(null);
  const [descTruncated, setDescTruncated] = useState(false);
  const [showFullDesc, setShowFullDesc] = useState(false);

  useEffect(() => {
    const el = descRef.current;
    if (el) setDescTruncated(el.scrollHeight - el.clientHeight > 2);
  }, [flipped, item.description]);

  const handleFlip = () => {
    setTilt(false); // stop the hint once the user interacts
    setOverlayVisible(false); // hide front overlays for the whole animation
    setFlipped((f) => !f);
  };
  const img = mode === "sprite" && hasSprite ? item.sprite_image : item.original_image;

  const hasLoc = item.lat != null && item.lng != null;
  const obscured = item.location_precision === "obscured";
  const colorLivery = formatColorLivery(item);
  const traits = item.traits || [];

  // Reverse-geocode to a friendly city/area name (lazy: only once flipped).
  useEffect(() => {
    if (!flipped || !hasLoc || place) return;
    let cancelled = false;
    fetch(
      `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${item.lat}&lon=${item.lng}&zoom=10&addressdetails=1`,
      { headers: { Accept: "application/json" } }
    )
      .then((r) => r.json())
      .then((d) => {
        if (cancelled) return;
        const a = d.address || {};
        const city = a.city || a.town || a.village || a.hamlet || a.suburb || a.county;
        const iso = a["ISO3166-2-lvl4"];
        const region = iso && iso.includes("-") ? iso.split("-")[1] : a.state || a.country;
        const name = [city, region].filter(Boolean).join(", ");
        if (name) setPlace(name);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [flipped, hasLoc, place, item.lat, item.lng]);

  const placeText = !hasLoc
    ? "No location available"
    : place || `${obscured ? "≈ " : ""}${item.lat.toFixed(3)}, ${item.lng.toFixed(3)}`;

  return (
    <div
      data-testid={`feed-card-${item.id}`}
      className="[perspective:1400px]"
      onClick={handleFlip}
    >
      <div
        className={`relative h-80 w-full cursor-pointer transition-transform duration-500 [transform-style:preserve-3d] ${
          tilt && !flipped ? "animate-hint-tilt" : ""
        }`}
        style={{ transform: flipped ? "rotateY(180deg)" : "rotateY(0deg)" }}
        onTransitionEnd={() => {
          // Only restore the front overlays once we're back on the front face.
          if (!flipped) setOverlayVisible(true);
        }}
      >
        {/* FRONT */}
        <div className="card-cozy absolute inset-0 flex flex-col overflow-hidden p-0 [backface-visibility:hidden]">
          <div className="relative aspect-video overflow-hidden bg-muted">
            <img
              key={mode}
              src={img}
              alt={`${item.make} ${item.model}`}
              className="h-full w-full object-cover animate-in fade-in duration-300"
            />
            {hasSprite && overlayVisible && (
              <div className="absolute left-2 top-2">
                <CardMediaToggle mode={mode} setMode={setMode} testid={`feed-toggle-${item.id}`} />
              </div>
            )}
            {hasLoc && overlayVisible && (
              <span className="chip absolute right-2 top-2 !py-0.5 text-xs">
                <MapPin className="h-3 w-3" />
                {obscured ? "approx" : "located"}
              </span>
            )}
          </div>
          <div className="flex flex-1 flex-col gap-2 p-3">
            <div className="flex items-stretch justify-between gap-2">
              <div className="flex flex-col gap-1">
                <p className="font-fredoka text-base font-semibold text-foreground">
                  {item.make} <span className="text-primary">{item.model}</span>
                </p>
                <p className="font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
                  {[item.vehicle_type, item.year].filter(Boolean).join(" · ") || "—"}
                  {colorLivery && (
                    <span data-testid={`feed-color-${item.id}`} className="text-secondary"> · {colorLivery}</span>
                  )}
                </p>
              </div>
              {traits.length > 0 && (
                <div
                  data-testid={`feed-traits-${item.id}`}
                  className="flex max-w-[45%] flex-wrap content-start justify-end gap-1"
                >
                  {traits.slice(0, 3).map((t) => (
                    <span
                      key={t}
                      className="rounded-full border-2 border-secondary/40 bg-secondary/10 px-2 py-0.5 font-fredoka text-[10px] font-semibold text-secondary"
                    >
                      {traitLabel(t)}
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div
              onClick={(e) => e.stopPropagation()}
              className="mt-auto flex justify-center border-t-2 border-dashed border-border pt-2"
            >
              <ReactionBar
                targetType="vehicle"
                targetId={item.id}
                counts={item.reactions}
                myReaction={item.my_reaction}
                testidPrefix={`feed-${item.id}`}
              />
            </div>
          </div>
        </div>

        {/* BACK */}
        <div className="card-cozy absolute inset-0 flex gap-3 p-4 [backface-visibility:hidden] [transform:rotateY(180deg)]">
          <div className="flex w-2/5 min-h-0 flex-col gap-2.5">
            <button
              data-testid={`feed-driver-${item.id}`}
              onClick={(e) => {
                e.stopPropagation();
                if (item.user_id) navigate(`/u/${item.user_id}`);
              }}
              disabled={!item.user_id}
              className="flex items-center gap-2.5 text-left disabled:cursor-default"
              title={item.user_id ? "View driver profile" : undefined}
            >
              {item.user_picture ? (
                <img
                  src={item.user_picture}
                  alt="driver"
                  className="h-11 w-11 shrink-0 rounded-full object-cover"
                />
              ) : (
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
                  <User className="h-6 w-6" />
                </span>
              )}
              <div className="min-w-0">
                <p className="font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
                  Spotted by
                </p>
                <p
                  className={`truncate font-fredoka text-sm font-semibold text-foreground ${
                    item.user_id ? "hover:text-primary" : ""
                  }`}
                >
                  {item.user_name || "Anon"}
                </p>
              </div>
            </button>
            <span className="font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
              {formatWhen(item.created_at)}
            </span>
            {item.description && (
              <div className="relative min-h-0 flex-1 overflow-hidden">
                <p
                  ref={descRef}
                  className="font-nunito text-sm leading-relaxed text-muted-foreground [-webkit-box-orient:vertical] [-webkit-line-clamp:6] [display:-webkit-box] overflow-hidden"
                >
                  {shortenToSentences(item.description)}
                </p>
                <div className="pointer-events-none absolute inset-x-0 bottom-0 h-5 bg-gradient-to-t from-card to-transparent" />
                {descTruncated && (
                  <button
                    data-testid={`feed-readmore-${item.id}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      setShowFullDesc(true);
                    }}
                    className="absolute bottom-0 right-0 z-10 rounded-tl-md bg-card pl-2 font-vt323 text-xs uppercase tracking-wider text-primary transition-colors hover:text-primary/70"
                  >
                    more
                  </button>
                )}
              </div>
            )}
          </div>
          <div className="flex min-h-0 flex-1 flex-col gap-1.5">
            <div className="relative min-h-0 flex-1 overflow-hidden rounded-lg border-2 border-border bg-muted">
              {flipped && hasLoc ? (
                <>
                  <MapContainer
                    center={[item.lat, item.lng]}
                    zoom={obscured ? 11 : 14}
                    dragging={false}
                    scrollWheelZoom={false}
                    doubleClickZoom={false}
                    zoomControl={false}
                    attributionControl={false}
                    className="h-full w-full"
                  >
                    <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                    <Marker position={[item.lat, item.lng]} icon={carIcon(obscured)} />
                    <InvalidateSize />
                  </MapContainer>
                  <button
                    data-testid={`feed-open-map-${item.id}`}
                    title="Open in map"
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/map?lat=${item.lat}&lng=${item.lng}&id=${item.id}`);
                    }}
                    className="absolute inset-0 z-[1000] cursor-pointer"
                  />
                </>
              ) : (
                <div className="flex h-full flex-col items-center justify-center gap-1.5 text-muted-foreground">
                  <MapPin className="h-6 w-6" />
                  <span className="font-vt323 text-sm uppercase tracking-wider">
                    No location available
                  </span>
                </div>
              )}
            </div>
            <span className="flex items-center gap-1 truncate font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
              {hasLoc && <MapPin className="h-3 w-3 shrink-0" />}
              {placeText}
            </span>
          </div>
        </div>
      </div>

      <Dialog open={showFullDesc} onOpenChange={setShowFullDesc}>
        <DialogContent
          onClick={(e) => e.stopPropagation()}
          data-testid={`feed-desc-dialog-${item.id}`}
          className="max-w-md"
        >
          <DialogHeader>
            <DialogTitle className="font-fredoka">
              {item.make} <span className="text-primary">{item.model}</span>
            </DialogTitle>
          </DialogHeader>
          <p className="max-h-[60vh] overflow-y-auto whitespace-pre-line font-nunito text-sm leading-relaxed text-muted-foreground">
            {item.description}
          </p>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function FeedPage() {
  const [searchParams] = useSearchParams();
  const [category, setCategory] = useState(
    searchParams.get("tab") === "routes" ? "routes" : "vehicles"
  );
  const [view, setView] = useState(searchParams.get("view") === "discover" ? "discover" : "feed");
  const [routeSearch, setRouteSearch] = useState("");
  const [routeSort, setRouteSort] = useState("newest");
  const [routeSource, setRouteSource] = useState("all");
  const [routeTag, setRouteTag] = useState(searchParams.get("vibe") || "all");
  const catchesRef = useRef(null);

  const handleVibeClick = (tag) => {
    setView("feed");
    setCategory("routes");
    setRouteTag(tag);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const handleTraitClick = (trait) => {
    setView("feed");
    setCategory("vehicles");
    setFilterTrait(trait);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const [items, setItems] = useState(null);
  const [counts, setCounts] = useState({});
  const [total, setTotal] = useState(0);
  const [feedRouteCount, setFeedRouteCount] = useState(null);
  const [showHint] = useState(() => {
    try {
      if (sessionStorage.getItem("pg-feed-hint")) return false;
      sessionStorage.setItem("pg-feed-hint", "1");
      return true;
    } catch {
      return true;
    }
  });
  const [filterType, setFilterType] = useState("all");
  const [filterTrait, setFilterTrait] = useState(searchParams.get("trait") || "all");
  const [traitCounts, setTraitCounts] = useState({});
  const [traitTotal, setTraitTotal] = useState(0);
  const [filterPaint, setFilterPaint] = useState("all");
  const [liveryCounts, setLiveryCounts] = useState({});
  const [colorCounts, setColorCounts] = useState({});
  const [sortBy, setSortBy] = useState("newest");
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const reqRef = useRef(0);
  const { setUser, user } = useAuth();
  const { settings } = useSettings();
  const [me, setMe] = useState(null);
  const [locating, setLocating] = useState(false);
  const navigate = useNavigate();

  // Acquire the viewer's location for "Nearest me" sorting: GPS -> saved home
  // -> gentle toast. Gated by the master location setting.
  const acquireLocation = useCallback(() => {
    return new Promise((resolve) => {
      if (me) return resolve(me);
      if (!settings.locationEnabled) {
        toast.info("Turn on location features in Settings to sort by distance.");
        return resolve(null);
      }
      const fallbackHome = () => {
        const h = user?.home_location;
        if (h && h.lat != null && h.lng != null) {
          const m = { lat: h.lat, lng: h.lng };
          setMe(m);
          toast.info("Using your saved home location.");
          resolve(m);
        } else {
          toast.error("Location unavailable — allow location access, or set a home location on your profile.");
          resolve(null);
        }
      };
      if (!navigator.geolocation) return fallbackHome();
      setLocating(true);
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLocating(false);
          const m = { lat: pos.coords.latitude, lng: pos.coords.longitude };
          setMe(m);
          resolve(m);
        },
        () => {
          setLocating(false);
          fallbackHome();
        },
        { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
      );
    });
  }, [me, settings.locationEnabled, user]);

  const handleVehicleSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setSortBy(val);
  };
  const handleRouteSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setRouteSort(val);
  };

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);

  useEffect(() => {
    api
      .get("/routes/feed/count")
      .then(({ data }) => setFeedRouteCount(data.count ?? 0))
      .catch(() => setFeedRouteCount(0));
  }, []);

  const loadCounts = useCallback(async (searchTerm) => {
    try {
      const { data } = await api.get(`/feed/type-counts?q=${encodeURIComponent(searchTerm || "")}`);
      setCounts(data.counts || {});
      setTotal(data.total || 0);
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/trait-counts?q=${encodeURIComponent(searchTerm || "")}`);
      setTraitCounts(data.counts || {});
      setTraitTotal(data.total || 0);
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/livery-counts?q=${encodeURIComponent(searchTerm || "")}`);
      setLiveryCounts(data.counts || {});
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/color-counts?q=${encodeURIComponent(searchTerm || "")}`);
      setColorCounts(data.counts || {});
    } catch {
      /* ignore */
    }
  }, []);

  const load = useCallback(
    async (skip, searchTerm, type, sort, trait, livery, color, reqId, meLoc) => {
      try {
        const geo = sort === "nearest" && meLoc ? `&lat=${meLoc.lat}&lng=${meLoc.lng}` : "";
        const { data } = await api.get(
          `/feed?limit=${PAGE}&skip=${skip}&q=${encodeURIComponent(
            searchTerm || ""
          )}&type=${encodeURIComponent(type)}&sort=${sort}&trait=${encodeURIComponent(
            trait || "all"
          )}&livery=${encodeURIComponent(livery || "all")}&color=${encodeURIComponent(color || "all")}${geo}`
        );
        if (reqId != null && reqId !== reqRef.current) return; // stale response
        setHasMore(data.length === PAGE);
        setItems((prev) => (skip === 0 ? data : [...(prev || []), ...data]));
      } catch (err) {
        if (err.response?.status === 401) {
          setUser(false);
          navigate("/login", { replace: true });
          return;
        }
        setItems([]);
      }
    },
    [navigate, setUser]
  );

  useEffect(() => {
    const id = ++reqRef.current;
    const p = paintParams(filterPaint);
    load(0, debouncedSearch, filterType, sortBy, filterTrait, p.livery, p.color, id, me);
    loadCounts(debouncedSearch);
  }, [debouncedSearch, filterType, sortBy, filterTrait, filterPaint, load, loadCounts, me]);

  // Scroll to + highlight a card when arriving from the map ("view in feed").
  // If the card isn't on the loaded page, fetch it once and prepend it.
  const focusId = searchParams.get("focus");
  const focusFetchedRef = useRef(null);
  useEffect(() => {
    if (!focusId || category !== "vehicles" || !items) return;
    const el = document.querySelector(`[data-testid="feed-card-${focusId}"]`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      el.classList.add("card-focus-highlight");
      const t = setTimeout(() => el.classList.remove("card-focus-highlight"), 2600);
      return () => clearTimeout(t);
    }
    if (focusFetchedRef.current === focusId) return;
    focusFetchedRef.current = focusId;
    api
      .get(`/public/scan/${focusId}`)
      .then(({ data }) =>
        setItems((prev) =>
          !prev || prev.some((x) => x.id === data.id) ? prev : [data, ...prev]
        )
      )
      .catch(() => {});
  }, [focusId, category, items]);


  const loadMore = async () => {
    setLoadingMore(true);
    const p = paintParams(filterPaint);
    await load(items.length, debouncedSearch, filterType, sortBy, filterTrait, p.livery, p.color, ++reqRef.current, me);
    setLoadingMore(false);
  };

  const typeEntries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const traitEntries = Object.entries(traitCounts).sort((a, b) => b[1] - a[1]);
  const liveryTotal = Object.values(liveryCounts).reduce((n, c) => n + c, 0);
  const paintOpts = paintOptions({ liveryCounts, colorCounts, liveryTotal });
  const searching = debouncedSearch.length > 0;

  return (
    <div data-testid="feed-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Users className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Community
        </h1>
      </div>
      <p className="mb-6 max-w-2xl font-nunito text-base text-muted-foreground">
        See what the community is spotting right now — fresh sprites and routes in the <b>Feed</b>, plus
        the live pulse, trending vibes and leaderboards under <b>Discover</b>.
      </p>

      {user?.is_guest && (
        <div
          data-testid="community-sample-flag"
          className="mb-6 flex items-center gap-2 rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 px-4 py-2.5"
        >
          <Sparkles className="h-4 w-4 shrink-0 text-primary" />
          <p className="font-nunito text-sm text-foreground">
            <strong>Sample Community</strong> — these are demo drivers to show how PixelGarage looks.
            Sign up to join the real community.
          </p>
        </div>
      )}

      <div
        data-testid="community-view-toggle"
        className="mb-8 inline-flex gap-1 rounded-2xl border-2 border-border bg-card p-1"
      >
        {[
          { id: "feed", label: "Feed", Icon: Rss },
          { id: "discover", label: "Discover", Icon: Compass },
        ].map((t) => {
          const active = view === t.id;
          return (
            <button
              key={t.id}
              data-testid={`community-view-${t.id}`}
              onClick={() => setView(t.id)}
              className={`flex items-center gap-2 rounded-xl px-4 py-2 font-fredoka text-sm font-semibold transition-colors duration-150 ${
                active
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              }`}
            >
              <t.Icon className="h-4 w-4" /> {t.label}
            </button>
          );
        })}
      </div>

      <div className={view === "discover" ? "" : "hidden"}>
        <CommunityPanel onVibeClick={handleVibeClick} onTraitClick={handleTraitClick} />
      </div>

      <div className={view === "feed" ? "" : "hidden"}>
      <h2 ref={catchesRef} className="mb-4 scroll-mt-24 font-fredoka text-xl font-bold text-foreground">Latest catches</h2>

      <div className="mb-6 flex w-full flex-col gap-2 sm:flex-row sm:items-center">
        <CategoryToggle
          value={category}
          onChange={setCategory}
          testid="feed-category"
          counts={{ vehicles: total, routes: feedRouteCount }}
        />
          <div className="w-full sm:w-64">
            {category === "vehicles" ? (
              <SearchBox
                value={search}
                onValueChange={setSearch}
                suggestUrl="/feed/suggest"
                placeholder="Search make or model…"
                inputTestid="feed-search-input"
                clearTestid="feed-search-clear"
              />
            ) : (
              <SearchBox
                value={routeSearch}
                onValueChange={setRouteSearch}
                suggestUrl="/routes/feed/suggest"
                placeholder="Search route name…"
                inputTestid="feed-route-search-input"
                clearTestid="feed-route-search-clear"
              />
            )}
          </div>
          {category === "vehicles" ? (
            <FilterSortMenu
              testid="feed-filter-sort"
              activeCount={(filterType !== "all" ? 1 : 0) + (filterTrait !== "all" ? 1 : 0) + paintActive(filterPaint)}
              sections={[
                {
                  key: "type",
                  label: "Vehicle type",
                  value: filterType,
                  onChange: setFilterType,
                  defaultId: "all",
                  options: [
                    { id: "all", label: "All", count: total },
                    ...typeEntries.map(([t, count]) => ({
                      id: t,
                      label: t,
                      count,
                      Icon: TYPE_ICONS[t] || Car,
                    })),
                  ],
                },
                ...(traitEntries.length > 0
                  ? [{
                      key: "trait",
                      label: "Traits",
                      value: filterTrait,
                      onChange: setFilterTrait,
                      defaultId: "all",
                      options: [
                        { id: "all", label: "All" },
                        { id: "__any__", label: "Any trait", count: traitTotal },
                        ...traitEntries.map(([tr, count]) => ({ id: tr, label: traitLabel(tr), count })),
                      ],
                    }]
                  : []),
                ...(paintOpts.length > 1
                  ? [{
                      key: "paint",
                      label: "Livery / Color",
                      value: filterPaint,
                      onChange: setFilterPaint,
                      defaultId: "all",
                      options: paintOpts,
                    }]
                  : []),
                {
                  key: "sort",
                  label: "Sort by",
                  value: sortBy,
                  onChange: handleVehicleSort,
                  defaultId: "newest",
                  options: FEED_SORTS,
                },
              ]}
            />
          ) : (
            <FilterSortMenu
              testid="feed-routes-filter-sort"
              activeCount={(routeSource !== "all" ? 1 : 0) + (routeTag !== "all" ? 1 : 0)}
              sections={[
                {
                  key: "source",
                  label: "Recorded via",
                  value: routeSource,
                  onChange: setRouteSource,
                  defaultId: "all",
                  options: ROUTE_SOURCES,
                },
                {
                  key: "vibe",
                  label: "Vibe",
                  value: routeTag,
                  onChange: setRouteTag,
                  defaultId: "all",
                  options: ROUTE_VIBES,
                },
                {
                  key: "sort",
                  label: "Sort by",
                  value: routeSort,
                  onChange: handleRouteSort,
                  defaultId: "newest",
                  options: ROUTE_SORTS,
                },
              ]}
            />
          )}
        </div>

      {category === "routes" ? (
        <RoutesGrid mine={false} search={routeSearch} sort={routeSort} source={routeSource} tag={routeTag} lat={routeSort === "nearest" ? me?.lat ?? null : null} lng={routeSort === "nearest" ? me?.lng ?? null : null} />
      ) : (
        <>
      <AdSlot slot="" testid="ad-feed-top" className="mb-6" />

      {items === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : items.length === 0 ? (
        <div className="card-cozy p-16 text-center font-nunito text-sm text-muted-foreground">
          {searching ? `No scans match “${debouncedSearch}”.` : "No scans yet — be the first to add one."}
        </div>
      ) : (
        <>
          <div
            data-testid="feed-grid"
            className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
          >
            {items.slice(0, items.length > 6 ? Math.ceil(items.length / 2) : items.length).map((item, i) => (
              <FeedCard key={item.id} item={item} hint={showHint && i === 0} />
            ))}
          </div>
          {items.length > 6 && (
            <>
              <AdSlot slot="" testid="ad-feed-mid" nudge className="my-6" />
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {items.slice(Math.ceil(items.length / 2)).map((item) => (
                  <FeedCard key={item.id} item={item} />
                ))}
              </div>
            </>
          )}
          {hasMore && (
            <div className="mt-8 flex justify-center">
              <button
                data-testid="feed-load-more"
                onClick={loadMore}
                disabled={loadingMore}
                className="btn-ghost-cozy flex items-center gap-2 px-6 py-3 disabled:opacity-50"
              >
                {loadingMore && <Loader2 className="h-4 w-4 animate-spin" />}
                Load more
              </button>
            </div>
          )}
        </>
      )}
        </>
      )}
      </div>

      <AdSlot slot="" testid="ad-feed-end" className="mt-6" />
    </div>
  );
}
