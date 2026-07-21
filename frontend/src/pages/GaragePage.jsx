import { useState, useEffect, useCallback, useRef } from "react";
import { toast } from "sonner";
import {
  Warehouse, Loader2, ScanLine, Sticker, Tag, Palette, Award, Shapes,
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers,
  Zap, Forklift, Mountain, Route as RouteIcon,
  Radio, MousePointerClick, Upload, Share2,
} from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import api from "@/lib/api";
import Gallery from "@/components/Gallery";
import TypeExplorer from "@/components/TypeExplorer";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import CategoryToggle from "@/components/CategoryToggle";
import RoutesGrid from "@/components/RoutesGrid";
import NewRouteButton from "@/components/NewRouteButton";
import RetroLoader from "@/components/RetroLoader";
import EmptyState from "@/components/EmptyState";
import AdSlot from "@/components/AdSlot";
import { ROUTE_TAGS } from "@/lib/routeTags";
import { traitLabel } from "@/lib/vehicleTraits";
import { paintParams, paintOptions, paintActive } from "@/lib/paintFilter";
import VehicleInfoOverlay from "@/components/VehicleInfoOverlay";
import ShareGarageDialog from "@/components/ShareGarageDialog";
import SignUpNudge from "@/components/SignUpNudge";
import { useAuth } from "@/context/AuthContext";
import { refreshNotifications } from "@/lib/notifications";

const PAGE = 24;

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Airplane: Plane, Helicopter: Plane, Train: TrainFront, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Other: Layers,
};

const SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "make", label: "Make A–Z" },
  { id: "type", label: "Type A–Z" },
];

const ROUTE_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "longest", label: "Longest" },
  { id: "shortest", label: "Shortest" },
];

const ROUTE_SOURCES = [
  { id: "all", label: "All" },
  { id: "live", label: "Live", Icon: Radio },
  { id: "manual", label: "Drawn", Icon: MousePointerClick },
  { id: "gpx", label: "GPX", Icon: Upload },
];

const ROUTE_VIBES = [{ id: "all", label: "Any vibe" }, ...ROUTE_TAGS];

export default function GaragePage() {
  const [searchParams] = useSearchParams();
  const [category, setCategory] = useState(
    ["routes", "types"].includes(searchParams.get("tab")) ? searchParams.get("tab") : "vehicles"
  );
  const [routeSearch, setRouteSearch] = useState("");
  const [routeSort, setRouteSort] = useState("newest");
  const [routeSource, setRouteSource] = useState("all");
  const [routeTag, setRouteTag] = useState("all");
  const [items, setItems] = useState(null);
  const [counts, setCounts] = useState({});
  const [total, setTotal] = useState(0);
  const [grandTotal, setGrandTotal] = useState(null);
  const [routeCount, setRouteCount] = useState(null);
  const [shareOpen, setShareOpen] = useState(false);
  const [showHint] = useState(() => {
    try {
      if (sessionStorage.getItem("pg-garage-hint")) return false;
      sessionStorage.setItem("pg-garage-hint", "1");
      return true;
    } catch {
      return true;
    }
  });
  const [filterType, setFilterType] = useState("all");
  const [filterPaint, setFilterPaint] = useState("all");
  const [liveryCounts, setLiveryCounts] = useState({});
  const [colorCounts, setColorCounts] = useState({});
  const [filterTrait, setFilterTrait] = useState("all");
  const [traitCounts, setTraitCounts] = useState({});
  const [traitTotal, setTraitTotal] = useState(0);
  const [filterTrim, setFilterTrim] = useState("all");
  const [trimCounts, setTrimCounts] = useState({});
  const [trimTotal, setTrimTotal] = useState(0);
  const [sortBy, setSortBy] = useState("newest");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [openId, setOpenId] = useState(null);
  const [spotlight, setSpotlight] = useState({});
  const fetchedFlagsRef = useRef(new Set());
  const reqRef = useRef(0);
  const { setUser, user } = useAuth();
  const navigate = useNavigate();

  const handle401 = useCallback(
    (err) => {
      if (err.response?.status === 401) {
        setUser(false);
        navigate("/login", { replace: true });
        return true;
      }
      return false;
    },
    [navigate, setUser]
  );

  // Debounce the search term.
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);

  // Route count for the toggle bubble.
  useEffect(() => {
    api
      .get("/routes/count")
      .then(({ data }) => setRouteCount(data.count ?? 0))
      .catch(() => setRouteCount(0));
  }, []);

  const loadCounts = useCallback(
    async (searchTerm, reqId) => {
      try {
        const { data } = await api.get(`/garage/type-counts?q=${encodeURIComponent(searchTerm || "")}`);
        if (reqId != null && reqId !== reqRef.current) return; // stale response
        setCounts(data.counts || {});
        setTotal(data.total || 0);
        if (!searchTerm) setGrandTotal(data.total || 0);
      } catch (err) {
        if (!handle401(err)) setGrandTotal(0);
      }
      try {
        const { data } = await api.get(`/garage/livery-counts?q=${encodeURIComponent(searchTerm || "")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setLiveryCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/color-counts?q=${encodeURIComponent(searchTerm || "")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setColorCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/trait-counts?q=${encodeURIComponent(searchTerm || "")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setTraitCounts(data.counts || {});
        setTraitTotal(data.total || 0);
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/trim-counts?q=${encodeURIComponent(searchTerm || "")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setTrimCounts(data.counts || {});
        setTrimTotal(data.total || 0);
      } catch {
        /* ignore */
      }
    },
    [handle401]
  );

  const load = useCallback(
    async (skip, type, sort, searchTerm, livery, color, trait, trim, reqId) => {
      try {
        const { data } = await api.get(
          `/garage?type=${encodeURIComponent(type)}&sort=${sort}&q=${encodeURIComponent(
            searchTerm || ""
          )}&livery=${encodeURIComponent(livery || "all")}&color=${encodeURIComponent(
            color || "all"
          )}&trait=${encodeURIComponent(trait || "all")}&trim=${encodeURIComponent(
            trim || "all"
          )}&skip=${skip}&limit=${PAGE}`
        );
        if (reqId != null && reqId !== reqRef.current) return; // stale response
        setHasMore(data.length === PAGE);
        setItems((prev) => (skip === 0 ? data : [...(prev || []), ...data]));
      } catch (err) {
        if (handle401(err)) return;
        setItems([]);
      }
    },
    [handle401]
  );

  // Reload list + counts whenever filter, sort, or search changes.
  useEffect(() => {
    const id = ++reqRef.current;
    const p = paintParams(filterPaint);
    load(0, filterType, sortBy, debouncedSearch, p.livery, p.color, filterTrait, filterTrim, id);
    loadCounts(debouncedSearch, id);
  }, [filterType, sortBy, debouncedSearch, filterPaint, filterTrait, filterTrim, load, loadCounts]);

  // Scroll to + highlight a card when arriving from the map ("view in garage").
  // If the card isn't on the loaded page, fetch it once and prepend it.
  const focusId = searchParams.get("focus");
  const focusFetchedRef = useRef(null);
  useEffect(() => {
    if (!focusId || category !== "vehicles" || !items) return;
    const el = document.querySelector(`[data-testid="gallery-card-${focusId}"]`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      el.classList.add("card-focus-highlight");
      const t = setTimeout(() => el.classList.remove("card-focus-highlight"), 2600);
      return () => clearTimeout(t);
    }
    if (focusFetchedRef.current === focusId) return;
    focusFetchedRef.current = focusId;
    api
      .get(`/garage/${focusId}`)
      .then(({ data }) =>
        setItems((prev) =>
          !prev || prev.some((x) => x.id === data.id) ? prev : [data, ...prev]
        )
      )
      .catch(() => {});
  }, [focusId, category, items]);


  // Fetch community spotlight flags (rarest / most-loved) for loaded vehicles.
  useEffect(() => {
    if (!items || items.length === 0) return;
    const missing = items.map((i) => i.id).filter((id) => !fetchedFlagsRef.current.has(id));
    if (missing.length === 0) return;
    missing.forEach((id) => fetchedFlagsRef.current.add(id));
    api
      .get(`/community/spotlight-flags?ids=${missing.join(",")}`)
      .then(({ data }) => setSpotlight((prev) => ({ ...prev, ...data })))
      .catch(() => {});
  }, [items]);

  // Delightful heads-up when one of your cars first enters a community spotlight.
  useEffect(() => {
    const userId = user?.user_id;
    if (!userId || user?.is_guest) return;
    const ids = Object.keys(spotlight);
    if (ids.length === 0 || !items) return;

    const seenKey = `pg-spotlight-seen:${userId}`;
    const knownKey = `pg-spotlight-known:${userId}`;
    let seen, known;
    try {
      seen = new Set(JSON.parse(localStorage.getItem(seenKey) || "[]"));
      known = new Set(JSON.parse(localStorage.getItem(knownKey) || "[]"));
    } catch {
      seen = new Set();
      known = new Set();
    }

    const byId = Object.fromEntries(items.map((i) => [i.id, i]));
    const fresh = [];
    for (const id of ids) {
      const v = byId[id];
      if (!v) continue; // wait until the vehicle's data is loaded
      const firstEncounter = !known.has(id);
      for (const [type, label, kind] of [["rarest", "Rarest Finds", "rarest"], ["top_liked", "Most Loved", "loved"]]) {
        const key = `${id}:${type}`;
        if (spotlight[id]?.[type]) {
          if (!seen.has(key)) {
            seen.add(key);
            if (!firstEncounter) fresh.push({ v, label, kind });
          }
        } else {
          seen.delete(key);
        }
      }
      known.add(id);
    }
    try {
      localStorage.setItem(seenKey, JSON.stringify([...seen]));
      localStorage.setItem(knownKey, JSON.stringify([...known]));
    } catch { /* ignore */ }

    fresh.slice(0, 3).forEach(({ v, label, kind }) => {
      toast.success(`Your ${v.make} ${v.model} just entered the community's ${label}!`);
      api.post("/notifications/spotlight", { id: v.id, kind }).catch(() => {});
    });
    if (fresh.length) refreshNotifications();
  }, [spotlight, items, user?.user_id, user?.is_guest]);

  const loadMore = async () => {
    setLoadingMore(true);
    const p = paintParams(filterPaint);
    await load(items.length, filterType, sortBy, debouncedSearch, p.livery, p.color, filterTrait, filterTrim);
    setLoadingMore(false);
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/garage/${id}`);
      setItems((h) => h.filter((r) => r.id !== id));
      loadCounts(debouncedSearch);
      toast.success("Removed from your garage");
    } catch {
      toast.error("Delete failed");
    }
  };

  const typeEntries = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const liveryTotal = Object.values(liveryCounts).reduce((n, c) => n + c, 0);
  const paintOpts = paintOptions({ liveryCounts, colorCounts, liveryTotal });
  const traitEntries = Object.entries(traitCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const trimEntries = Object.entries(trimCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const searching = debouncedSearch.length > 0;
  const adsActive = Boolean(process.env.REACT_APP_ADSENSE_CLIENT) && !user?.is_pro;

  const garageVehicleSections = [
    {
      key: "type",
      label: "Vehicle type",
      value: filterType,
      onChange: setFilterType,
      defaultId: "all",
      options: [
        { id: "all", label: "All", count: total },
        ...typeEntries.map(([t, count]) => ({ id: t, label: t, count, Icon: TYPE_ICONS[t] || Car })),
      ],
    },
    ...(paintOpts.length > 1
      ? [{
          key: "paint",
          label: "Livery / Color",
          value: filterPaint,
          onChange: setFilterPaint,
          defaultId: "all",
          options: paintOpts.map((o) => ({ ...o, Icon: o.id.startsWith("c:") ? Palette : Sticker })),
        }]
      : []),
    ...(traitEntries.length > 0
      ? [{
          key: "trait",
          label: "Traits",
          value: filterTrait,
          onChange: setFilterTrait,
          defaultId: "all",
          options: [
            { id: "all", label: "All" },
            { id: "__any__", label: "Any trait", count: traitTotal, Icon: Tag },
            ...traitEntries.map(([tr, count]) => ({ id: tr, label: traitLabel(tr), count, Icon: Tag })),
          ],
        }]
      : []),
    ...(trimEntries.length > 0
      ? [{
          key: "trim",
          label: "Trim",
          value: filterTrim,
          onChange: setFilterTrim,
          defaultId: "all",
          options: [
            { id: "all", label: "All" },
            { id: "__any__", label: "Any trim", count: trimTotal, Icon: Award },
            ...trimEntries.map(([tm, count]) => ({ id: tm, label: tm, count, Icon: Award })),
          ],
        }]
      : []),
    { key: "sort", label: "Sort", value: sortBy, onChange: setSortBy, defaultId: "newest", options: SORTS.map((s) => ({ id: s.id, label: s.label })) },
  ];

  const garageRouteSections = [
    { key: "source", label: "Recorded via", value: routeSource, onChange: setRouteSource, defaultId: "all", options: ROUTE_SOURCES },
    { key: "vibe", label: "Vibe", value: routeTag, onChange: setRouteTag, defaultId: "all", options: ROUTE_VIBES },
    { key: "sort", label: "Sort", value: routeSort, onChange: setRouteSort, defaultId: "newest", options: ROUTE_SORTS },
  ];

  return (
    <div data-testid="garage-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Warehouse className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          My Garage
        </h1>
        {!user?.is_guest && (
          <button
            type="button"
            data-testid="share-garage-btn"
            onClick={() => setShareOpen(true)}
            className="btn-ghost-cozy ml-auto flex items-center gap-2 px-4 py-2 text-sm"
          >
            <Share2 className="h-4 w-4" /> <span className="hidden sm:inline">Share garage</span>
          </button>
        )}
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Your whole collection, parked in one place. Filter by type, search for that one special ride,
        and watch your fleet grow. Tap any sprite to pop the hood on its details, or flip to the Routes
        tab to revisit every drive.
      </p>

      <div
        data-testid="garage-sticky-controls"
        className="sticky top-[var(--app-header-h)] z-30 -mx-4 mb-6 border-b-2 border-border/60 bg-background/95 px-4 py-3 backdrop-blur-md sm:-mx-8 sm:px-8"
      >
        <div className="flex w-full flex-col gap-2 sm:flex-row sm:items-center">
        <CategoryToggle
          value={category}
          onChange={setCategory}
          testid="garage-category"
          options={[
            { id: "vehicles", label: "Vehicles", Icon: Car },
            { id: "routes", label: "Routes", Icon: RouteIcon },
            { id: "types", label: "Types", Icon: Shapes },
          ]}
          counts={{ vehicles: grandTotal, routes: routeCount }}
        />
        {category !== "types" && (
        <div className="w-full sm:w-64">
          {category === "vehicles" ? (
            <SearchBox
              value={search}
              onValueChange={setSearch}
              suggestUrl="/garage/suggest"
              placeholder="Search make or model…"
              inputTestid="garage-search-input"
              clearTestid="garage-search-clear"
            />
          ) : (
            <SearchBox
              value={routeSearch}
              onValueChange={setRouteSearch}
              suggestUrl="/routes/suggest"
              placeholder="Search route name…"
              inputTestid="garage-route-search-input"
              clearTestid="garage-route-search-clear"
            />
          )}
        </div>
        )}
        {category === "vehicles" ? (
          <FilterSortMenu
            testid="garage-filter-sort"
            activeCount={(filterType !== "all" ? 1 : 0) + paintActive(filterPaint) + (filterTrait !== "all" ? 1 : 0) + (filterTrim !== "all" ? 1 : 0)}
            sections={garageVehicleSections}
          />
        ) : category === "routes" ? (
          <FilterSortMenu
            testid="garage-routes-filter-sort"
            activeCount={(routeSource !== "all" ? 1 : 0) + (routeTag !== "all" ? 1 : 0)}
            sections={garageRouteSections}
          />
        ) : null}
        {category === "routes" && !user?.is_guest && (
          <NewRouteButton
            autoOpen={searchParams.get("new") === "1"}
            className="sm:ml-auto"
          />
        )}
        </div>
      </div>

      <ActiveFilterChips
        sections={category === "types" ? [] : category === "vehicles" ? garageVehicleSections : garageRouteSections}
        testid="garage-active-filters"
      />

      {category === "types" ? (
        <TypeExplorer
          counts={counts}
          onViewAll={(type) => {
            setCategory("vehicles");
            setFilterType(type);
          }}
        />
      ) : category === "routes" ? (
        <RoutesGrid mine={true} search={routeSearch} sort={routeSort} source={routeSource} tag={routeTag} />
      ) : (
      <>
      {grandTotal == null ? (
        <div className="flex justify-center py-20">
          <RetroLoader label="Loading garage" size="lg" />
        </div>
      ) : grandTotal === 0 ? (
        user?.is_guest ? (
          <div
            data-testid="garage-empty"
            className="card-cozy flex flex-col items-center gap-4 p-16 text-center"
          >
            <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/15 text-primary">
              <Warehouse className="h-8 w-8" />
            </span>
            <p className="font-fredoka text-xl font-semibold text-foreground">
              Your garage starts here
            </p>
            <p className="max-w-md font-nunito text-sm text-muted-foreground">
              You're exploring in demo mode. Create a free account to scan real vehicles and build
              your own collection — meanwhile, browse the live Community feed and Map to see what
              other drivers have caught.
            </p>
            <SignUpNudge
              testid="garage-guest-nudge"
              className="mt-2 w-full max-w-md"
              message="Ready to start collecting? It's free."
              cta="Create free account"
            />
            <Link to="/scan" data-testid="garage-scan-cta" className="btn-ghost-cozy mt-1 px-6 py-3">
              Try the demo scan
            </Link>
          </div>
        ) : (
        <EmptyState
          testid="garage-empty"
          title="Your garage is empty"
          description="Scan your first vehicle to start your collection — every ride becomes a pixel-art sprite."
        >
          <Link to="/scan" data-testid="garage-scan-cta" className="btn-primary-cozy px-6 py-3">
            Start Scanning
          </Link>
        </EmptyState>
        )
      ) : (
        <>
          {items === null ? (
            <div className="flex justify-center py-16">
              <RetroLoader size="lg" />
            </div>
          ) : items.length === 0 ? (
            <EmptyState
              testid="garage-filter-empty"
              title={searching ? "No matches" : "Nothing here yet"}
              description={
                searching
                  ? `No vehicles match “${debouncedSearch}”.`
                  : `No ${filterType} vehicles yet — go catch one!`
              }
            />
          ) : (
            <>
              {items.length > 6 && adsActive ? (
                <>
                  <Gallery
                    items={items.slice(0, Math.ceil(items.length / 2))}
                    onDelete={handleDelete}
                    onOpen={(item) => setOpenId(item.id)}
                    hintFirst={showHint}
                    spotlight={spotlight}
                  />
                  <AdSlot slot="" testid="ad-garage-mid" nudge className="my-6" />
                  <Gallery
                    items={items.slice(Math.ceil(items.length / 2))}
                    onDelete={handleDelete}
                    onOpen={(item) => setOpenId(item.id)}
                    spotlight={spotlight}
                  />
                </>
              ) : (
                <Gallery
                  items={items}
                  onDelete={handleDelete}
                  onOpen={(item) => setOpenId(item.id)}
                  hintFirst={showHint}
                  spotlight={spotlight}
                />
              )}
              {hasMore && (
                <div className="mt-8 flex justify-center">
                  <button
                    data-testid="garage-load-more"
                    onClick={loadMore}
                    disabled={loadingMore}
                    className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-6 py-3 font-fredoka font-semibold text-foreground transition-transform hover:bg-muted active:translate-y-1 active:border-b-2 disabled:opacity-60"
                  >
                    {loadingMore && <Loader2 className="h-4 w-4 animate-spin" />} Load more
                  </button>
                </div>
              )}
            </>
          )}
          <AdSlot slot="" testid="ad-garage-end" className="mt-8" />
        </>
      )}
      </>
      )}

      {openId && (
        <VehicleInfoOverlay
          records={items}
          startId={openId}
          spotlight={spotlight}
          onClose={() => setOpenId(null)}
          onDelete={handleDelete}
          onNotesSaved={(id, notes) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, notes } : r)))
          }
          onTraitsSaved={(id, traits) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, traits } : r)))
          }
          onOwnedSaved={(id, owned) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, owned } : r)))
          }
        />
      )}
      <ShareGarageDialog open={shareOpen} onOpenChange={setShareOpen} />
    </div>
  );
}
