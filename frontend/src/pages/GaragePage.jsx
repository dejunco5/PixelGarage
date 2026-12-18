import { useState, useEffect, useCallback, useRef } from "react";
import { toast } from "sonner";
import {
  Warehouse, Loader2, Sticker, Tag, Palette, Shapes, Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, Route as RouteIcon, ToyBrick, CalendarDays, Radio, MousePointerClick, Upload, Share2, Rocket, Heart, PaintBucket, Award, Camera,
  Landmark,
} from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import api from "@/lib/api";
import Gallery from "@/components/Gallery";
import TypeExplorer from "@/components/TypeExplorer";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import { FILTER_STYLES, styleCount } from "@/components/StylePicker";
import { raritySections } from "@/lib/rarityFilter";
import { kindSections, visibilitySections } from "@/lib/kind";
import { bodySections } from "@/lib/bodyFilter";
import { CreateButton } from "@/components/CreateMenu";
import { SHARE_BTN } from "@/lib/shareButton";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import CategoryToggle from "@/components/CategoryToggle";
import PageHeader from "@/components/PageHeader";
import RoutesGrid from "@/components/RoutesGrid";
import EventsPanel from "@/components/EventsPanel";
import GarageLandmarks from "@/components/GarageLandmarks";
import { EVENT_TYPES } from "@/lib/eventUtils";
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from "@/components/ui/drawer";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { ROUTE_TAGS } from "@/lib/routeTags";
import { traitLabel } from "@/lib/vehicleTraits";
import { paintParams, paintOptions, paintActive } from "@/lib/paintFilter";
import VehicleInfoOverlay from "@/components/VehicleInfoOverlay";
import ShareGarageDialog from "@/components/ShareGarageDialog";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { refreshNotifications } from "@/lib/notifications";
import useMyLocation from "@/hooks/useMyLocation";
import { landmarkSections } from "@/lib/landmarkFilters";

const PAGE = 24;

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Aircraft: Plane, Airplane: Plane, Helicopter: Plane, Train: TrainFront, Spacecraft: Rocket, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

const SORTS = [
  { id: "newest", label: "Newest uploaded" },
  { id: "oldest", label: "Oldest uploaded" },
  { id: "spotted_newest", label: "Newest spotted" },
  { id: "spotted_oldest", label: "Oldest spotted" },
  { id: "make", label: "Make A–Z" },
  { id: "type", label: "Type A–Z" },
  { id: "hearted", label: "Most loved", Icon: Heart },
];

const ROUTE_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "longest", label: "Longest" },
  { id: "shortest", label: "Shortest" },
  { id: "hearted", label: "Most loved", Icon: Heart },
];

const EVENT_SORTS = [
  { id: "default", label: "Soonest" },
  { id: "hearted", label: "Most loved", Icon: Heart },
];

const ROUTE_SOURCES = [
  { id: "all", label: "All" },
  { id: "live", label: "Live", Icon: Radio },
  { id: "manual", label: "Drawn", Icon: MousePointerClick },
  { id: "gpx", label: "GPX", Icon: Upload },
];

const ROUTE_VIBES = ROUTE_TAGS;  // no "All": nothing selected = no vibe filter

export default function GaragePage() {
  const [searchParams] = useSearchParams();
  const [category, setCategory] = useState(
    ["routes", "events", "landmarks"].includes(searchParams.get("tab")) ? searchParams.get("tab") : "vehicles"
  );
  const isVehicleList = category === "vehicles";
  const [routeSearch, setRouteSearch] = useState("");
  const [routeSort, setRouteSort] = useState("newest");
  const [routeSource, setRouteSource] = useState([]);
  const [routeTag, setRouteTag] = useState([]);
  const [eventSearch, setEventSearch] = useState("");
  const [eventType, setEventType] = useState([]);
  const [eventTypeCounts, setEventTypeCounts] = useState({});
  const [eventSort, setEventSort] = useState("default");
  const [lmSearch, setLmSearch] = useState("");
  const [lmCats, setLmCats] = useState([]);
  const [lmCountries, setLmCountries] = useState([]);
  const [lmSort, setLmSort] = useState("newest");
  const [lmCountryOptions, setLmCountryOptions] = useState([]);
  const { me: lmMe, acquireLocation } = useMyLocation();
  const [typesOpen, setTypesOpen] = useState(false);
  const [items, setItems] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [counts, setCounts] = useState({});
  const [total, setTotal] = useState(0);
  const [grandTotal, setGrandTotal] = useState(null);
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
  const [filterType, setFilterType] = useState([]);
  const [filterPaint, setFilterPaint] = useState([]);
  const [liveryCounts, setLiveryCounts] = useState({});
  const [colorCounts, setColorCounts] = useState({});
  const [filterTrait, setFilterTrait] = useState([]);
  const [traitCounts, setTraitCounts] = useState({});
  const [traitTotal, setTraitTotal] = useState(0);
  const [filterTrim, setFilterTrim] = useState([]);
  const [trimCounts, setTrimCounts] = useState({});
  const [trimTotal, setTrimTotal] = useState(0);
  const [filterStyle, setFilterStyle] = useState([]);
  const [styleCounts, setStyleCounts] = useState({});
  const [filterRarity, setFilterRarity] = useState([]);
  const [rarityCounts, setRarityCounts] = useState({});
  const [filterKind, setFilterKind] = useState([]);
  const [kindCounts, setKindCounts] = useState({});
  const kindRef = useRef([]);
  kindRef.current = filterKind;
  const [filterVis, setFilterVis] = useState([]);
  const [visCounts, setVisCounts] = useState({});
  const visRef = useRef([]);
  visRef.current = filterVis;
  const [filterBody, setFilterBody] = useState([]);
  const [bodyCounts, setBodyCounts] = useState({});
  const bodyRef = useRef([]);
  bodyRef.current = filterBody;
  const [sortBy, setSortBy] = useState("newest");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [openId, setOpenId] = useState(null);
  const [openRect, setOpenRect] = useState(null);
  const [spotlight, setSpotlight] = useState({});
  const fetchedFlagsRef = useRef(new Set());
  const reqRef = useRef(0);
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();

  // Debounce the search term.
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);

  const loadCounts = useCallback(
    async (searchTerm, reqId, filters = {}) => {
      const { type = [], trait = [], paint = [], trim = [], style = [], rarity = [], kind = [], vis = [], body = [] } = filters;
      const pp = paintParams(paint);
      const qs = (skip) => {
        const p = new URLSearchParams();
        p.set("q", searchTerm || "");
        if (skip !== "type" && type.length) p.set("type", type.join(","));
        if (skip !== "trait" && trait.length) p.set("trait", trait.join(","));
        if (skip !== "paint") {
          if (pp.livery) p.set("livery", pp.livery);
          if (pp.color) p.set("color", pp.color);
        }
        if (skip !== "trim" && trim.length) p.set("trim", trim.join(","));
        if (skip !== "style" && style.length) p.set("style", style.join(","));
        if (skip !== "rarity" && rarity.length) p.set("rarity", rarity.join(","));
        if (skip !== "kind" && kind.length) p.set("kind", kind.join(","));
        if (skip !== "vis" && vis.length) p.set("vis", vis.join(","));
        if (skip !== "body" && body.length) p.set("body", body.join(","));
        return p.toString();
      };
      try {
        const { data } = await api.get(`/garage/type-counts?${qs("type")}`);
        if (reqId != null && reqId !== reqRef.current) return; // stale response
        setCounts(data.counts || {});
        setTotal(data.total || 0);
        if (!searchTerm && type.length === 0 && trait.length === 0 && paint.length === 0 && trim.length === 0 && style.length === 0 && rarity.length === 0 && kind.length === 0 && vis.length === 0 && body.length === 0) {
          setGrandTotal(data.total || 0);
        }
      } catch (e) {
        // Guest (401): empty-state CTA. Real failures: show the retry panel, not an empty garage.
        if (e?.response?.status !== 401) setLoadError(true);
        setCounts({});
        setTotal(0);
        setGrandTotal(0);
      }
      try {
        const { data } = await api.get(`/garage/livery-counts?${qs("paint")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setLiveryCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/color-counts?${qs("paint")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setColorCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/trait-counts?${qs("trait")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setTraitCounts(data.counts || {});
        setTraitTotal(data.total || 0);
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/trim-counts?${qs("trim")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setTrimCounts(data.counts || {});
        setTrimTotal(data.total || 0);
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/style-counts?${qs("style")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setStyleCounts({ ...(data.counts || {}), __any__: data.total || 0, __none__: data.no_artwork || 0 });
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/rarity-counts?${qs("rarity")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setRarityCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/kind-counts?${qs("kind")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setKindCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/visibility-counts?${qs("vis")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setVisCounts(data.counts || {});
      } catch {
        /* ignore */
      }
      try {
        const { data } = await api.get(`/garage/body-counts?${qs("body")}`);
        if (reqId != null && reqId !== reqRef.current) return;
        setBodyCounts(data.counts || {});
      } catch {
        /* ignore */
      }
    },
    []
  );

  const load = useCallback(
    async (skip, type, sort, searchTerm, livery, color, trait, trim, styleFilter, reqId, rarityFilter) => {
      try {
        const { data } = await api.get(
          `/garage?type=${encodeURIComponent(type)}&sort=${sort}&q=${encodeURIComponent(
            searchTerm || ""
          )}&livery=${encodeURIComponent(livery || "all")}&color=${encodeURIComponent(
            color || "all"
          )}&trait=${encodeURIComponent(trait || "all")}&trim=${encodeURIComponent(
            trim || "all"
          )}&style=${encodeURIComponent(styleFilter || "all")}&rarity=${encodeURIComponent(rarityFilter || "all")}&kind=${encodeURIComponent(kindRef.current.join(",") || "all")}&vis=${encodeURIComponent(visRef.current.join(",") || "all")}&body=${encodeURIComponent(bodyRef.current.join(","))}&skip=${skip}&limit=${PAGE}`
        );
        if (reqId != null && reqId !== reqRef.current) return; // stale response
        setHasMore(data.length === PAGE);
        setLoadError(false);
        setItems((prev) => (skip === 0 ? data : [...(prev || []), ...data]));
      } catch (e) {
        // Guests (401) see the empty-state CTA; real failures get a retry panel.
        if (e?.response?.status !== 401 && skip === 0) setLoadError(true);
        setItems((prev) => (skip === 0 ? [] : prev));
      }
    },
    []
  );

  // Reload list + counts whenever filter, sort, or search changes.
  useEffect(() => {
    const id = ++reqRef.current;
    const p = paintParams(filterPaint);
    load(0, filterType, sortBy, debouncedSearch, p.livery, p.color, filterTrait, filterTrim, filterStyle, id, filterRarity);
    loadCounts(debouncedSearch, id, { type: filterType, trait: filterTrait, paint: filterPaint, trim: filterTrim, style: filterStyle, rarity: filterRarity, kind: filterKind, vis: filterVis, body: filterBody });
  }, [filterType, sortBy, debouncedSearch, filterPaint, filterTrait, filterTrim, filterStyle, filterRarity, filterKind, filterVis, filterBody, load, loadCounts, reloadKey]);

  // Scroll to + highlight a card when arriving from the map ("view in garage").
  // If the card isn't on the loaded page, fetch it once and prepend it.
  const focusId = searchParams.get("focus");
  const focusFetchedRef = useRef(null);
  useEffect(() => {
    if (!focusId || !isVehicleList || !items) return;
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
  }, [focusId, category, items, isVehicleList]);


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
    await load(items.length, filterType, sortBy, debouncedSearch, p.livery, p.color, filterTrait, filterTrim, filterStyle, undefined, filterRarity);
    setLoadingMore(false);
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/garage/${id}`);
      setItems((h) => h.filter((r) => r.id !== id));
      loadCounts(debouncedSearch, null, { type: filterType, trait: filterTrait, paint: filterPaint, trim: filterTrim, style: filterStyle, rarity: filterRarity, kind: filterKind, vis: filterVis, body: filterBody });
      toast.success("Removed from your garage");
    } catch {
      toast.error("Couldn't delete that. Please try again.");
    }
  };

  const handleEventFacets = useCallback((c) => setEventTypeCounts(c), []);

  const typeEntries = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const liveryTotal = Object.values(liveryCounts).reduce((n, c) => n + c, 0);
  const paintOpts = paintOptions({ liveryCounts, colorCounts, liveryTotal });
  const traitEntries = Object.entries(traitCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const trimEntries = Object.entries(trimCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const styleEntries = FILTER_STYLES.map((s) => [s.id, s.label, styleCount(styleCounts, s.id)]).filter(([, , c]) => c > 0);
  const searching = debouncedSearch.length > 0;

  const garageVehicleSections = [
    {
      key: "type",
      label: "Vehicle type",
      multi: true,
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
          label: "Livery / Colour",
          multi: true,
          value: filterPaint,
          onChange: setFilterPaint,
          defaultId: "all",
          options: paintOpts.map((o) => ({ ...o, Icon: o.id.startsWith("c:") ? PaintBucket : Sticker })),
        }]
      : []),
    ...(traitEntries.length > 0
      ? [{
          key: "trait",
          label: "Traits",
          multi: true,
          value: filterTrait,
          onChange: setFilterTrait,
          defaultId: "all",
          options: [
            { id: "__any__", label: "Any trait", count: traitTotal, Icon: Award },
            ...traitEntries.map(([tr, count]) => ({ id: tr, label: traitLabel(tr), count, Icon: Award })),
          ],
        }]
      : []),
    ...(trimEntries.length > 0
      ? [{
          key: "trim",
          label: "Trim",
          multi: true,
          value: filterTrim,
          onChange: setFilterTrim,
          defaultId: "all",
          options: [
            { id: "__any__", label: "Any trim", count: trimTotal, Icon: Tag },
            ...trimEntries.map(([tm, count]) => ({ id: tm, label: tm, count, Icon: Tag })),
          ],
        }]
      : []),
    ...(styleEntries.length > 0 || styleCounts.__none__ > 0
      ? [{
          key: "style",
          label: "Artwork style",
          multi: true,
          value: filterStyle,
          onChange: setFilterStyle,
          defaultId: "all",
          options: [
            { id: "__any__", label: "Any artwork", count: styleCounts.__any__, Icon: Palette },
            ...(styleCounts.__none__ > 0 ? [{ id: "__none__", label: "No artwork", count: styleCounts.__none__, Icon: Camera }] : []),
            ...styleEntries.map(([id, label, count]) => ({ id, label, count, Icon: Palette })),
          ],
        }]
      : []),
    ...raritySections({ value: filterRarity, onChange: setFilterRarity, counts: rarityCounts }),
    ...kindSections({ value: filterKind, onChange: setFilterKind, counts: kindCounts }),
    ...bodySections({ value: filterBody, onChange: setFilterBody, counts: bodyCounts }),
    ...visibilitySections({ value: filterVis, onChange: setFilterVis, counts: visCounts }),
    { key: "sort", label: "Sort", value: sortBy, onChange: setSortBy, defaultId: "newest", options: SORTS.map((s) => ({ id: s.id, label: s.label })) },
  ];

  const garageRouteSections = [
    { key: "source", label: "Recorded via", multi: true, value: routeSource, onChange: setRouteSource, defaultId: "all", options: ROUTE_SOURCES },
    { key: "vibe", label: "Vibe", multi: true, value: routeTag, onChange: setRouteTag, defaultId: "all", options: ROUTE_VIBES },
    { key: "sort", label: "Sort", value: routeSort, onChange: setRouteSort, defaultId: "newest", options: ROUTE_SORTS },
  ];

  const onLmSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setLmSort(val);
  };
  const garageLandmarkSections = landmarkSections({ prefix: "garage-lm", cats: lmCats, setCats: setLmCats, countries: lmCountries,
    setCountries: setLmCountries, countryOptions: lmCountryOptions.map((name) => ({ name })), sort: lmSort, onSort: onLmSort,
    sorts: ["newest", "oldest", "name", "nearest"], defaultSort: "newest" });
  const garageEventSections = [
    {
      key: "type",
      label: "Type",
      multi: true,
      value: eventType,
      onChange: setEventType,
      defaultId: "all",
      options: [
        { id: "all", label: "All" },
        ...EVENT_TYPES.filter((t) => (eventTypeCounts[t] || 0) > 0).map((t) => ({ id: t, label: t, count: eventTypeCounts[t] })),
      ],
    },
    { key: "sort", label: "Sort", value: eventSort, onChange: setEventSort, defaultId: "default", options: EVENT_SORTS },
  ];

  return (
    <div data-testid="garage-page">
      <PageHeader
        icon={Warehouse}
        title="Garage"
        subtitle="Your whole collection, parked in one place — artworks and routes."
        testid="garage-header"
        action={
          !user?.is_guest && (
            <button
              type="button"
              data-testid="share-garage-btn"
              onClick={() => setShareOpen(true)}
              className={SHARE_BTN}
            >
              <Share2 className="icon-md" /> <span className="hidden sm:inline">Share your garage</span>
            </button>
          )
        }
      />

      <div
        data-testid="garage-sticky-controls"
        className="sticky top-[var(--app-header-h)] z-30 -mx-4 mb-6 border-b-2 border-border/60 bg-background/95 px-4 py-3 backdrop-blur-md sm:-mx-8 sm:px-8"
      >
        <div className="flex w-full flex-col gap-2 lg:flex-row lg:items-center">
        <CategoryToggle
          value={category}
          onChange={setCategory}
          testid="garage-category"
          options={[
            { id: "vehicles", label: "Vehicles", Icon: Car },
            { id: "routes", label: "Routes", Icon: RouteIcon },
            { id: "events", label: "Events", Icon: CalendarDays },
            { id: "landmarks", label: "Landmarks", Icon: Landmark },
          ]}
        />
        {/* One button fits beside the search on phones; the vehicle tab's two buttons drop to their own row. */}
        <div data-testid="garage-search-filter-row" className={`flex w-full gap-2 lg:w-auto lg:flex-1 ${isVehicleList ? "flex-col sm:flex-row sm:items-center" : "flex-row items-center"}`}>
        <div className="w-full min-w-0 sm:flex-1 lg:max-w-xs">
          {isVehicleList ? (
            <SearchBox
              value={search}
              onValueChange={setSearch}
              suggestUrl="/garage/suggest"
              placeholder="Search make or model…"
              inputTestid="garage-search-input"
              clearTestid="garage-search-clear"
            />
          ) : category === "routes" ? (
            <SearchBox
              value={routeSearch}
              onValueChange={setRouteSearch}
              suggestUrl="/routes/suggest"
              placeholder="Search route name…"
              inputTestid="garage-route-search-input"
              clearTestid="garage-route-search-clear"
            />
          ) : category === "landmarks" ? (
            <SearchBox
              value={lmSearch}
              onValueChange={setLmSearch}
              placeholder="Search your landmarks…"
              inputTestid="garage-landmarks-search-input"
              clearTestid="garage-landmarks-search-clear"
            />
          ) : (
            <SearchBox
              value={eventSearch}
              onValueChange={setEventSearch}
              placeholder="Search your events…"
              inputTestid="garage-event-search-input"
              clearTestid="garage-event-search-clear"
            />
          )}
        </div>
        {isVehicleList ? (
          <div className="flex items-center gap-2">
            <FilterSortMenu
              testid="garage-filter-sort"
              activeCount={filterType.length + paintActive(filterPaint) + filterTrait.length + filterTrim.length + filterStyle.length + filterRarity.length + filterKind.length + filterVis.length + filterBody.length}
              sections={garageVehicleSections}
            />
            <button
              type="button"
              data-testid="garage-types-btn"
              onClick={() => setTypesOpen(true)}
              className="btn-ghost-cozy btn-md shrink-0 whitespace-nowrap"
            >
              <Shapes className="icon-md text-primary" /> Types
            </button>
          </div>
        ) : category === "routes" ? (
          <FilterSortMenu
            testid="garage-routes-filter-sort"
            activeCount={routeSource.length + routeTag.length}
            sections={garageRouteSections}
          />
        ) : category === "landmarks" ? (
          <FilterSortMenu
            testid="garage-landmarks-filter-sort"
            activeCount={lmCats.length + lmCountries.length + (lmSort !== "newest" ? 1 : 0)}
            sections={garageLandmarkSections}
          />
        ) : (
          <FilterSortMenu
            testid="garage-events-filter-sort"
            activeCount={eventType.length}
            sections={garageEventSections}
          />
        )}
        </div>
        </div>
      </div>

      <ActiveFilterChips
        sections={category === "vehicles" ? garageVehicleSections : category === "routes" ? garageRouteSections : category === "landmarks" ? garageLandmarkSections : garageEventSections}
        testid="garage-active-filters"
      />

      {category === "landmarks" ? (
        <GarageLandmarks search={lmSearch} cats={lmCats} countries={lmCountries} sort={lmSort} me={lmMe} onCountries={setLmCountryOptions} />
      ) : category === "events" ? (
        <EventsPanel
          scope="mine"
          types={eventType}
          onFacets={handleEventFacets}
          search={eventSearch}
          sort={eventSort === "hearted" ? "hearted" : ""}
          backTo="/garage?tab=events"
        />
      ) : category === "routes" ? (
        <RoutesGrid mine={true} search={routeSearch} sort={routeSort} source={routeSource} tag={routeTag} />
      ) : (
      <>
      {loadError ? (
        <LoadError testid="garage-load-error" what="your garage" onRetry={() => { setLoadError(false); setItems(null); setReloadKey((k) => k + 1); }} />
      ) : grandTotal == null ? (
        <SkeletonFeedGrid count={6} />
      ) : grandTotal === 0 ? (
        user?.is_guest ? (
          <EmptyState
            testid="garage-empty"
            variant="locked"
            title="Your garage starts here"
            description="Create a free account to capture real vehicles and build your own collection."
          >
            <button
              type="button"
              data-testid="garage-guest-signup"
              onClick={() => promptSignup("Create a free account to start your collection — it's free.")}
              className="btn-primary-cozy btn-md"
            >
              Create free account
            </button>
            <Link to="/capture" data-testid="garage-scan-cta" className="btn-ghost-cozy btn-md">
              Try the demo capture
            </Link>
          </EmptyState>
        ) : (
        <EmptyState
          testid="garage-empty"
          title="Your garage is empty"
          description="Capture your first vehicle to start your collection. Take a photo, then let AI scan it or add the details yourself."
        >
          <CreateButton id="vehicle" testid="garage-scan-cta" />
        </EmptyState>
        )
      ) : (
        <>
          {items === null ? (
            <SkeletonFeedGrid count={6} />
          ) : items.length === 0 ? (
            <EmptyState
              testid="garage-filter-empty"
              variant="filtered"
              title={searching ? "No matches" : "Nothing here yet"}
              description={
                searching
                  ? `No vehicles match “${debouncedSearch}”.`
                  : `No ${filterType.length === 1 ? `${filterType[0]} ` : ""}vehicles yet — go spot one!`
              }
            />
          ) : (
            <>
              <Gallery
                items={items}
                onDelete={handleDelete}
                onOpen={(item, rect) => {
                  setOpenRect(rect || null);
                  setOpenId(item.id);
                }}
                hintFirst={showHint}
                spotlight={spotlight}
              />
              {hasMore && (
                <div className="mt-8 flex justify-center">
                  <button
                    data-testid="garage-load-more"
                    onClick={loadMore}
                    disabled={loadingMore}
                    className="btn-ghost-cozy btn-md disabled:opacity-60"
                  >
                    {loadingMore && <Loader2 className="icon-md animate-spin" />} Load more
                  </button>
                </div>
              )}
            </>
          )}
        </>
      )}
      </>
      )}

      {openId && (
        <VehicleInfoOverlay
          records={items}
          startId={openId}
          originRect={openRect}
          spotlight={spotlight}
          onClose={() => setOpenId(null)}
          onDelete={handleDelete}
          onNotesSaved={(id, notes) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, notes } : r)))
          }
          onTraitsSaved={(id, traits) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, traits } : r)))
          }
          onSpriteSaved={(id, sprite_image, art_style) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, sprite_image, sprite_status: "ok", ...(art_style ? { art_style } : {}) } : r)))
          }
          onRecordScanned={(rec) =>
            setItems((prev) => prev.map((r) => (r.id === rec.id ? { ...r, ...rec } : r)))
          }
          onOwnedSaved={(id, owned) =>
            setItems((prev) => prev.map((r) => (r.id === id ? { ...r, owned } : r)))
          }
        />
      )}
      <ShareGarageDialog open={shareOpen} onOpenChange={setShareOpen} />

      <Drawer open={typesOpen} onOpenChange={setTypesOpen}>
        <DrawerContent data-testid="garage-types-drawer" className="max-h-[85vh]">
          <DrawerHeader className="pb-2">
            <DrawerTitle className="font-fredoka text-section font-bold text-foreground">Vehicle types</DrawerTitle>
          </DrawerHeader>
          <div className="overflow-y-auto px-4 pb-6">
            <TypeExplorer
              counts={counts}
              onViewAll={(type) => {
                setTypesOpen(false);
                setCategory("vehicles");
                setFilterType([type]);
              }}
            />
          </div>
        </DrawerContent>
      </Drawer>
    </div>
  );
}
