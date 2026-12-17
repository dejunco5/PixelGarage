import { useState, useEffect, useCallback, useRef } from "react";
import { useSearchParams } from "react-router-dom";
import { Newspaper, Loader2, Users, Compass, LocateFixed, Heart, Route as RouteIcon, Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, CalendarDays, ToyBrick, Radio, MousePointerClick, Upload, Sparkles, BookOpen, Palette, History, User, Rocket, Tag, PaintBucket, Sticker, Award, Camera, Landmark, MapPinCheck, Clock } from "lucide-react";
import api from "@/lib/api";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import { FILTER_STYLES, styleCount } from "@/components/StylePicker";
import { raritySections } from "@/lib/rarityFilter";
import { kindSections } from "@/lib/kind";
import { bodySections } from "@/lib/bodyFilter";
import { CreateButton } from "@/components/CreateMenu";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import CategoryToggle from "@/components/CategoryToggle";
import PageHeader from "@/components/PageHeader";
import CommunityPanel from "@/components/CommunityPanel";
import EventsPanel from "@/components/EventsPanel";
import LandmarksPanel from "@/components/LandmarksPanel";
import { LANDMARK_CATEGORIES } from "@/lib/landmarks";
import NewsPanel from "@/components/NewsPanel";
import EncyclopediaBrowser from "@/components/EncyclopediaBrowser";
import FeedCard from "@/components/FeedCard";
import SceneGallery from "@/components/SceneGallery";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import RoutesGrid from "@/components/RoutesGrid";
import { ROUTE_TAGS } from "@/lib/routeTags";
import { EVENT_TYPES } from "@/lib/eventUtils";
import { traitLabel } from "@/lib/vehicleTraits";
import { paintParams, paintOptions, paintActive } from "@/lib/paintFilter";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { useSettings } from "@/context/SettingsContext";
import { useReactionStore } from "@/context/ReactionsContext";
import { toast } from "sonner";

const PAGE = 24;

const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Aircraft: Plane, Airplane: Plane, Helicopter: Plane, Train: TrainFront, Spacecraft: Rocket, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

const FEED_SORTS = [
  { id: "newest", label: "Newest uploaded" },
  { id: "oldest", label: "Oldest uploaded" },
  { id: "spotted_newest", label: "Newest spotted" },
  { id: "spotted_oldest", label: "Oldest spotted" },
  { id: "make", label: "Make A–Z" },
  { id: "nearest", label: "Nearest me", Icon: LocateFixed },
  { id: "hearted", label: "Most loved", Icon: Heart },
];

const ROUTE_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "longest", label: "Longest" },
  { id: "shortest", label: "Shortest" },
  { id: "nearest", label: "Nearest me", Icon: LocateFixed },
  { id: "hearted", label: "Most loved", Icon: Heart },
];

const ROUTE_SOURCES = [
  { id: "all", label: "All" },
  { id: "live", label: "Live", Icon: Radio },
  { id: "manual", label: "Drawn", Icon: MousePointerClick },
  { id: "gpx", label: "GPX", Icon: Upload },
];

const ROUTE_VIBES = ROUTE_TAGS;  // no "All": nothing selected = no vibe filter

const CATEGORY_OPTIONS = [
  { id: "vehicles", label: "Vehicles", Icon: Car },
  { id: "routes", label: "Routes", Icon: RouteIcon },
  { id: "events", label: "Events", Icon: CalendarDays },
  { id: "landmarks", label: "Landmarks", Icon: Landmark },
];


export default function FeedPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [category, setCategory] = useState(() => {
    const tab = searchParams.get("tab");
    const v = searchParams.get("view");
    if (tab === "routes") return "routes";
    if (tab === "events" || v === "events") return "events";
    if (tab === "landmarks") return "landmarks";
    return "vehicles";
  });
  const [view, setView] = useState(() => {
    const v = searchParams.get("view");
    if (v === "discover") return "discover";
    if (v === "news") return "news";
    if (v === "encyclopedia") return "encyclopedia";
    return "feed";
  });
  // Keep the view in sync with the ?view= param so tapping a spotlight
  // notification switches to Discover even when already on the Community page.
  // Events now lives as a Feed category, so ?view=events opens the Feed view
  // with the Events tab active.
  useEffect(() => {
    const v = searchParams.get("view");
    if (v === "discover") setView("discover");
    else if (v === "news") setView("news");
    else if (v === "encyclopedia") setView("encyclopedia");
    else if (v === "events") { setView("feed"); setCategory("events"); }
    else if (v === "feed") setView("feed");
    if (searchParams.get("tab") === "landmarks") { setView("feed"); setCategory("landmarks"); }
  }, [searchParams]);
  // Mirror the view into ?view= so Back from a page opened here (e.g. a route) returns to it.
  useEffect(() => {
    const cur = searchParams.get("view") || "feed";
    if (cur === view || (cur === "events" && view === "feed")) return;
    const p = new URLSearchParams(searchParams);
    ["view", "focus", "comments", "panel", "t", "focusTile", "focusScene"].forEach((k) => p.delete(k));
    if (view !== "feed") p.set("view", view);
    setSearchParams(p, { replace: true });
  }, [view]); // eslint-disable-line react-hooks/exhaustive-deps
  const [routeSearch, setRouteSearch] = useState("");
  const [routeSort, setRouteSort] = useState("newest");
  const [routeSource, setRouteSource] = useState([]);
  const [routeTag, setRouteTag] = useState(() => {
    const v = searchParams.get("vibe");
    return v ? [v] : [];
  });
  const [eventScope, setEventScope] = useState("upcoming");
  const [eventType, setEventType] = useState([]);
  const [eventTypeCounts, setEventTypeCounts] = useState({});
  const [eventSort, setEventSort] = useState("default");
  const [landmarkCats, setLandmarkCats] = useState([]);
  const [landmarkSort, setLandmarkSort] = useState("loved");
  const [landmarkCounts, setLandmarkCounts] = useState({});
  const [eventSearch, setEventSearch] = useState("");
  const catchesRef = useRef(null);
  const tabScrollRef = useRef(null);
  const [tabFade, setTabFade] = useState(false);
  // Show a right-edge fade on the section tab bar only while it can scroll further.
  const updateTabFade = useCallback(() => {
    const el = tabScrollRef.current;
    if (el) setTabFade(el.scrollWidth - el.clientWidth - el.scrollLeft > 4);
  }, []);
  useEffect(() => {
    updateTabFade();
    window.addEventListener("resize", updateTabFade);
    return () => window.removeEventListener("resize", updateTabFade);
  }, [updateTabFade]);

  const handleVibeClick = (tag) => {
    setView("feed");
    setCategory("routes");
    setRouteTag([tag]);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const handleTraitClick = (trait) => {
    setView("feed");
    setCategory("vehicles");
    setFilterTrait([trait]);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const handleTypeClick = (type) => {
    setView("feed");
    setCategory("vehicles");
    setFilterType([type]);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const handleMakeClick = (make) => {
    setView("feed");
    setCategory("vehicles");
    setFilterMake(make);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const handleColorClick = (color) => {
    setView("feed");
    setCategory("vehicles");
    setFilterPaint([`c:${color}`]);  // the existing Livery / Color filter
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const handleStyleClick = (style) => {
    setView("feed");
    setCategory("vehicles");
    setFilterStyle([style]);
    setTimeout(() => catchesRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  };
  const [items, setItems] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [counts, setCounts] = useState({});
  const [total, setTotal] = useState(0);
  const [showHint] = useState(() => {
    try {
      if (sessionStorage.getItem("pg-feed-hint")) return false;
      sessionStorage.setItem("pg-feed-hint", "1");
      return true;
    } catch {
      return true;
    }
  });
  const [filterType, setFilterType] = useState([]);
  const [filterTrait, setFilterTrait] = useState(() => {
    const t = searchParams.get("trait");
    return t ? [t] : [];
  });
  const [traitCounts, setTraitCounts] = useState({});
  const [traitTotal, setTraitTotal] = useState(0);
  const [filterPaint, setFilterPaint] = useState([]);
  const [liveryCounts, setLiveryCounts] = useState({});
  const [colorCounts, setColorCounts] = useState({});
  const [filterTrim, setFilterTrim] = useState([]);
  const [trimCounts, setTrimCounts] = useState({});
  const [trimTotal, setTrimTotal] = useState(0);
  const [filterScene, setFilterScene] = useState("all");
  const [filterStyle, setFilterStyle] = useState([]);
  const [styleCounts, setStyleCounts] = useState({});
  const [filterRarity, setFilterRarity] = useState([]);
  const [rarityCounts, setRarityCounts] = useState({});
  const [filterKind, setFilterKind] = useState([]);
  const [kindCounts, setKindCounts] = useState({});
  const kindRef = useRef([]);
  kindRef.current = filterKind;
  const [filterBody, setFilterBody] = useState([]);
  const [bodyCounts, setBodyCounts] = useState({});
  const bodyRef = useRef([]);
  bodyRef.current = filterBody;
  // Make filter (exact make), set from Discover's Trending Make or ?make=; shown as a menu section only while set.
  const [filterMake, setFilterMake] = useState(() => searchParams.get("make") || "");
  const makeRef = useRef("");
  makeRef.current = filterMake;
  const [sortBy, setSortBy] = useState("newest");
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  // ?q= pre-fills the search (e.g. "See all in Community" from the encyclopedia).
  const [search, setSearch] = useState(() => searchParams.get("q") || "");
  const [debouncedSearch, setDebouncedSearch] = useState(() => searchParams.get("q") || "");
  const reqRef = useRef(0);
  const [spotlight, setSpotlight] = useState({});
  const [followingOnly, setFollowingOnly] = useState(false);
  const fetchedFlagsRef = useRef(new Set());
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  const { settings } = useSettings();
  const { seedReactions } = useReactionStore();
  const [me, setMe] = useState(null);
  const [, setLocating] = useState(false);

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
  const handleEventSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setEventSort(val);
  };
  const handleEventFacets = useCallback((c) => setEventTypeCounts(c), []);
  const handleLandmarkSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setLandmarkSort(val);
  };
  useEffect(() => {
    if (category !== "landmarks") return;
    api.get("/landmarks/counts").then(({ data }) => setLandmarkCounts(data || {})).catch(() => {});
  }, [category]);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);

  const loadCounts = useCallback(async (searchTerm, filters = {}) => {
    const { type = [], trait = [], paint = [], trim = [], style = [], rarity = [], kind = [], body = [] } = filters;
    const pp = paintParams(paint);
    // Build a facet query string that applies every active group EXCEPT `skip`,
    // so each facet's counts reflect the other filters you've already chosen.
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
      if (skip !== "body" && body.length) p.set("body", body.join(","));
      return p.toString();
    };
    try {
      const { data } = await api.get(`/feed/type-counts?${qs("type")}`);
      setCounts(data.counts || {});
      setTotal(data.total || 0);
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/trait-counts?${qs("trait")}`);
      setTraitCounts(data.counts || {});
      setTraitTotal(data.total || 0);
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/livery-counts?${qs("paint")}`);
      setLiveryCounts(data.counts || {});
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/color-counts?${qs("paint")}`);
      setColorCounts(data.counts || {});
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/trim-counts?${qs("trim")}`);
      setTrimCounts(data.counts || {});
      setTrimTotal(data.total || 0);
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/style-counts?${qs("style")}`);
      setStyleCounts({ ...(data.counts || {}), __any__: data.total || 0, __none__: data.no_artwork || 0 });
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/rarity-counts?${qs("rarity")}`);
      setRarityCounts(data.counts || {});
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/kind-counts?${qs("kind")}`);
      setKindCounts(data.counts || {});
    } catch {
      /* ignore */
    }
    try {
      const { data } = await api.get(`/feed/body-counts?${qs("body")}`);
      setBodyCounts(data.counts || {});
    } catch {
      /* ignore */
    }
  }, []);

  const load = useCallback(
    async (skip, searchTerm, type, sort, trait, livery, color, trim, style, reqId, meLoc, following, scene, cursor, rarity) => {
      try {
        const geo = sort === "nearest" && meLoc ? `&lat=${meLoc.lat}&lng=${meLoc.lng}` : "";
        const foll = following ? "&following=true" : "";
        const sc = scene ? "&scene=true" : "";
        // Keyset pagination for the default "newest" sort: page by the last item's
        // (created_at, id) so deep scrolls stay fast. Other sorts use skip.
        const ks =
          sort === "newest" && cursor?.before
            ? `&before=${encodeURIComponent(cursor.before)}&before_id=${encodeURIComponent(cursor.beforeId || "")}`
            : "";
        const { data } = await api.get(
          `/feed?limit=${PAGE}&skip=${skip}&q=${encodeURIComponent(
            searchTerm || ""
          )}&type=${encodeURIComponent(type)}&sort=${sort}&trait=${encodeURIComponent(
            trait || "all"
          )}&livery=${encodeURIComponent(livery || "all")}&color=${encodeURIComponent(color || "all")}&trim=${encodeURIComponent(trim || "all")}&style=${encodeURIComponent(style || "all")}&rarity=${encodeURIComponent(rarity || "all")}&kind=${encodeURIComponent(kindRef.current.join(",") || "all")}&body=${encodeURIComponent(bodyRef.current.join(","))}&make=${encodeURIComponent(makeRef.current)}${geo}${foll}${sc}${ks}`
        );
        if (reqId != null && reqId !== reqRef.current) return; // stale response
        seedReactions(data);
        setHasMore(data.length === PAGE);
        setLoadError(false);
        setItems((prev) => (skip === 0 ? data : [...(prev || []), ...data]));
      } catch (e) {
        // Anonymous browsing: a 401 on a personal fetch just shows empty.
        if (e?.response?.status !== 401 && skip === 0) setLoadError(true);
        setItems((prev) => (skip === 0 ? [] : prev));
      }
    },
    [seedReactions]
  );

  useEffect(() => {
    const id = ++reqRef.current;
    const p = paintParams(filterPaint);
    load(0, debouncedSearch, filterType, sortBy, filterTrait, p.livery, p.color, filterTrim, filterStyle, id, me, followingOnly, filterScene === "scene", undefined, filterRarity);
    loadCounts(debouncedSearch, { type: filterType, trait: filterTrait, paint: filterPaint, trim: filterTrim, style: filterStyle, rarity: filterRarity, kind: filterKind, body: filterBody });
  }, [debouncedSearch, filterType, sortBy, filterTrait, filterPaint, filterTrim, filterStyle, filterRarity, filterKind, filterBody, filterMake, filterScene, load, loadCounts, me, followingOnly, reloadKey]);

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

  // Deep-link from a "Scene of the Week" notification: scroll to + highlight
  // the matching card in SceneShowcase (a Discover-view child, not part of
  // CommunityPanel — it loads its own data async, so poll for it rather than
  // depend on this page's `items`/`view` state). `?t=` lets a repeat click
  // re-trigger the highlight even when the scene id hasn't changed.
  const focusScene = searchParams.get("focusScene");
  const focusSceneNonce = searchParams.get("t");
  useEffect(() => {
    if (!focusScene) return undefined;
    let tries = 0;
    const iv = setInterval(() => {
      tries += 1;
      const el = document.querySelector(`[data-testid="scene-of-week-item-${focusScene}"]`);
      if (el && el.offsetParent !== null) {
        clearInterval(iv);
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        el.classList.add("card-focus-highlight");
        setTimeout(() => el.classList.remove("card-focus-highlight"), 2600);
        return;
      }
      if (tries >= 24) clearInterval(iv); // give up after ~6s
    }, 250);
    return () => clearInterval(iv);
  }, [focusScene, focusSceneNonce]);

  // Fetch community spotlight flags (rarest / most-loved) for loaded vehicles.
  useEffect(() => {
    if (category !== "vehicles" || !items || items.length === 0) return;
    const missing = items.map((i) => i.id).filter((id) => id && !fetchedFlagsRef.current.has(id));
    if (missing.length === 0) return;
    missing.forEach((id) => fetchedFlagsRef.current.add(id));
    api
      .get(`/community/spotlight-flags?ids=${missing.join(",")}`)
      .then(({ data }) => setSpotlight((prev) => ({ ...prev, ...data })))
      .catch(() => {});
  }, [items, category]);


  const loadMore = async () => {
    setLoadingMore(true);
    const p = paintParams(filterPaint);
    const last = items && items.length ? items[items.length - 1] : null;
    const cursor =
      sortBy === "newest" && last ? { before: last.created_at, beforeId: last.id } : null;
    await load(items.length, debouncedSearch, filterType, sortBy, filterTrait, p.livery, p.color, filterTrim, filterStyle, ++reqRef.current, me, followingOnly, filterScene === "scene", cursor, filterRarity);
    setLoadingMore(false);
  };

  const typeEntries = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const traitEntries = Object.entries(traitCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const trimEntries = Object.entries(trimCounts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const liveryTotal = Object.values(liveryCounts).reduce((n, c) => n + c, 0);
  const paintOpts = paintOptions({ liveryCounts, colorCounts, liveryTotal });
  const searching = debouncedSearch.length > 0;

  const followingSection =
    user && !user.is_guest
      ? [{
          key: "following",
          label: "People",
          value: followingOnly ? "following" : "all",
          onChange: (v) => setFollowingOnly(v === "following"),
          defaultId: "all",
          options: [
            { id: "all", label: "Everyone" },
            { id: "following", label: "Following", Icon: Users },
          ],
        }]
      : [];

  const feedVehicleSections = [
    ...followingSection,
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
    ...(paintOpts.length > 1
      ? [{ key: "paint", label: "Livery / Colour", multi: true, value: filterPaint, onChange: setFilterPaint, defaultId: "all", options: paintOpts.map((o) => ({ ...o, Icon: o.id.startsWith("c:") ? PaintBucket : Sticker })) }]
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
    ...(FILTER_STYLES.some((s) => styleCount(styleCounts, s.id) > 0) || styleCounts.__none__ > 0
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
            ...FILTER_STYLES.filter((s) => styleCount(styleCounts, s.id) > 0).map((s) => ({ id: s.id, label: s.label, count: styleCount(styleCounts, s.id), Icon: Palette })),
          ],
        }]
      : []),
    ...raritySections({ value: filterRarity, onChange: setFilterRarity, counts: rarityCounts }),
    ...kindSections({ value: filterKind, onChange: setFilterKind, counts: kindCounts }),
    ...bodySections({ value: filterBody, onChange: setFilterBody, counts: bodyCounts }),
    ...(filterMake
      ? [{ key: "make", label: "Make", value: filterMake, onChange: (v) => setFilterMake(v === "all" ? "" : v), defaultId: "all",
          options: [{ id: "all", label: "All makes" }, { id: filterMake, label: filterMake }] }]
      : []),
    {
      key: "scene",
      label: "Background",
      value: filterScene,
      onChange: setFilterScene,
      defaultId: "all",
      options: [
        { id: "all", label: "All" },
        { id: "scene", label: "Scenes", Icon: Sparkles },
      ],
    },
    { key: "sort", label: "Sort", value: sortBy, onChange: handleVehicleSort, defaultId: "newest", options: FEED_SORTS },
  ];

  const feedRouteSections = [
    ...followingSection,
    { key: "source", label: "Recorded via", multi: true, value: routeSource, onChange: setRouteSource, defaultId: "all", options: ROUTE_SOURCES },
    { key: "vibe", label: "Vibe", multi: true, value: routeTag, onChange: setRouteTag, defaultId: "all", options: ROUTE_VIBES },
    { key: "sort", label: "Sort", value: routeSort, onChange: handleRouteSort, defaultId: "newest", options: ROUTE_SORTS },
  ];

  const feedEventSections = [
    {
      key: "scope",
      label: "Show",
      value: eventScope,
      onChange: setEventScope,
      defaultId: "upcoming",
      options: [
        { id: "upcoming", label: "Upcoming", Icon: CalendarDays },
        { id: "past", label: "Past", Icon: History },
        { id: "mine", label: "Mine", Icon: User },
      ],
    },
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
    {
      key: "sort",
      label: "Sort",
      value: eventSort,
      onChange: handleEventSort,
      defaultId: "default",
      options: [
        { id: "default", label: "Soonest" },
        { id: "nearest", label: "Nearest me", Icon: LocateFixed },
        { id: "hearted", label: "Most loved", Icon: Heart },
      ],
    },
  ];
  const feedLandmarkSections = [
    {
      key: "lmcat",
      label: "Category",
      multi: true,
      value: landmarkCats,
      onChange: setLandmarkCats,
      defaultId: "all",
      options: [
        { id: "all", label: "All" },
        ...LANDMARK_CATEGORIES.map((c) => ({ id: c.id, label: c.label, Icon: c.Icon, count: landmarkCounts[c.id] })),
      ],
    },
    {
      key: "lmsort",
      label: "Sort",
      value: landmarkSort,
      onChange: handleLandmarkSort,
      defaultId: "loved",
      options: [
        { id: "loved", label: "Most loved", Icon: Heart },
        { id: "visited", label: "Most visited", Icon: MapPinCheck },
        { id: "nearest", label: "Nearest", Icon: LocateFixed },
        { id: "recent", label: "Newest check-ins", Icon: Clock },
      ],
    },
  ];

  return (
    <div data-testid="feed-page">
      <PageHeader
        icon={Users}
        title="Community"
        subtitle="Fresh artworks, routes, events and leaderboards from drivers everywhere."
        testid="community-header"
      />

      <div className="relative mb-8 inline-block max-w-full">
        <div
          ref={tabScrollRef}
          onScroll={updateTabFade}
          data-testid="community-view-toggle"
          className="inline-flex max-w-full gap-1 overflow-x-auto overscroll-x-contain touch-pan-x rounded-2xl border-2 border-border bg-card p-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
        >
        {[
          { id: "feed", label: "Feed", Icon: Newspaper },
          { id: "discover", label: "Discover", Icon: Compass },
          { id: "news", label: "News", Icon: Newspaper },
          { id: "encyclopedia", label: "Encyclopedia", Icon: BookOpen },
        ].map((t) => {
          const active = view === t.id;
          return (
            <button
              key={t.id}
              data-testid={`community-view-${t.id}`}
              onClick={() => setView(t.id)}
              className={`pill-cozy whitespace-nowrap${active ? " is-on" : ""}`}
            >
              <t.Icon className="h-4 w-4" /> {t.label}
            </button>
          );
        })}
        </div>
        <div
          aria-hidden
          data-testid="community-view-scroll-hint"
          className={`pointer-events-none absolute inset-y-0 right-0 w-14 rounded-r-2xl bg-gradient-to-l from-card via-card/70 to-transparent transition-opacity duration-200 ${tabFade ? "opacity-100" : "opacity-0"}`}
        />
      </div>

      <div className={view === "discover" ? "" : "hidden"}>
        <CommunityPanel onVibeClick={handleVibeClick} onTraitClick={handleTraitClick} onTypeClick={handleTypeClick} onStyleClick={handleStyleClick} onMakeClick={handleMakeClick} onColorClick={handleColorClick} />
      </div>

      {view === "news" && <NewsPanel />}

      {view === "encyclopedia" && <EncyclopediaBrowser />}

      <div ref={catchesRef} className={`scroll-mt-24 ${view === "feed" ? "" : "hidden"}`}>

      <div
        data-testid="feed-sticky-controls"
        className="sticky top-[var(--app-header-h)] z-30 -mx-4 mb-6 border-b-2 border-border/60 bg-background/95 px-4 py-3 backdrop-blur-md sm:-mx-8 sm:px-8"
      >
        <div className="flex w-full flex-col gap-2 lg:flex-row lg:items-center">
          <div className="contents">
            <CategoryToggle
              value={category}
              onChange={setCategory}
              testid="feed-category"
              options={CATEGORY_OPTIONS}
            />
          </div>
          <div data-testid="feed-search-filter-row" className="flex w-full flex-col gap-2 sm:flex-row sm:items-center lg:w-auto lg:flex-1">
          <div className="w-full min-w-0 sm:flex-1 lg:max-w-xs">
            {category === "vehicles" ? (
              <SearchBox
                value={search}
                onValueChange={setSearch}
                suggestUrl="/feed/suggest"
                placeholder="Search make or model…"
                inputTestid="feed-search-input"
                clearTestid="feed-search-clear"
              />
            ) : category === "routes" ? (
              <SearchBox
                value={routeSearch}
                onValueChange={setRouteSearch}
                suggestUrl="/routes/feed/suggest"
                placeholder="Search route name…"
                inputTestid="feed-route-search-input"
                clearTestid="feed-route-search-clear"
              />
            ) : category === "landmarks" ? null : (
              <SearchBox
                value={eventSearch}
                onValueChange={setEventSearch}
                placeholder="Search events…"
                inputTestid="events-search-input"
                clearTestid="events-search-clear"
              />
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {category === "vehicles" ? (
              <FilterSortMenu
                testid="feed-filter-sort"
                activeCount={(followingOnly ? 1 : 0) + filterType.length + filterTrait.length + paintActive(filterPaint) + filterTrim.length + filterStyle.length + filterRarity.length + filterKind.length + filterBody.length + (filterMake ? 1 : 0) + (filterScene !== "all" ? 1 : 0)}
                sections={feedVehicleSections}
              />
            ) : category === "routes" ? (
              <FilterSortMenu
                testid="feed-routes-filter-sort"
                activeCount={(followingOnly ? 1 : 0) + routeSource.length + routeTag.length}
                sections={feedRouteSections}
              />
            ) : category === "landmarks" ? (
              <FilterSortMenu
                testid="feed-landmarks-filter-sort"
                activeCount={landmarkCats.length + (landmarkSort !== "loved" ? 1 : 0)}
                sections={feedLandmarkSections}
              />
            ) : (
              <FilterSortMenu
                testid="feed-events-filter-sort"
                activeCount={(eventScope !== "upcoming" ? 1 : 0) + eventType.length}
                sections={feedEventSections}
              />
            )}
          </div>
          </div>
        </div>
      </div>

      <ActiveFilterChips
        sections={category === "vehicles" ? feedVehicleSections : category === "routes" ? feedRouteSections : category === "landmarks" ? feedLandmarkSections : feedEventSections}
        testid="feed-active-filters"
      />

      {category === "landmarks" ? (
        <LandmarksPanel categories={landmarkCats} sort={landmarkSort} me={me} />
      ) : category === "events" ? (
        <EventsPanel
          scope={eventScope}
          types={eventType}
          onFacets={handleEventFacets}
          search={eventSearch}
          near={eventSort === "nearest"}
          sort={eventSort === "hearted" ? "hearted" : ""}
          me={me}
        />
      ) : category === "routes" ? (
        <RoutesGrid mine={false} search={routeSearch} sort={routeSort} source={routeSource} tag={routeTag} following={followingOnly} lat={routeSort === "nearest" ? me?.lat ?? null : null} lng={routeSort === "nearest" ? me?.lng ?? null : null} />
      ) : (
        <>
      {filterScene !== "scene" && !searching && (
        <SceneGallery onOpenScenes={() => setFilterScene("scene")} />
      )}

      {loadError ? (
        <LoadError testid="feed-load-error" what="the community" onRetry={() => { setLoadError(false); setItems(null); setReloadKey((k) => k + 1); }} />
      ) : items === null ? (
        <SkeletonFeedGrid count={6} />
      ) : items.length === 0 ? (
        searching ? (
          <EmptyState
            testid="feed-search-empty"
            variant="filtered"
            title="No matches"
            description={`No spots match “${debouncedSearch}”.`}
          />
        ) : (
          <EmptyState
            testid="feed-empty"
            title="The community garage is just getting started"
            description="No rides have been spotted yet. Be the first to put a vehicle artwork on the board — every spot you share shows up right here for the whole community."
          >
            {user?.is_guest ? (
              <button
                data-testid="feed-empty-signup"
                onClick={() => promptSignup("Sign up free to add the very first ride.")}
                className="btn-primary-cozy btn-md mt-2"
              >
                Create free account
              </button>
            ) : (
              <CreateButton id="vehicle" testid="feed-empty-scan-cta" />
            )}
          </EmptyState>
        )
      ) : (
        <>
          <div
            data-testid="feed-grid"
            className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children"
          >
            {items.map((item, i) => (
              <FeedCard key={item.id} item={item} spotlight={spotlight[item.id]} hint={showHint && i === 0} />
            ))}
          </div>
          {hasMore && (
            <div className="mt-8 flex justify-center">
              <button
                data-testid="feed-load-more"
                onClick={loadMore}
                disabled={loadingMore}
                className="btn-ghost-cozy btn-md disabled:opacity-50"
              >
                {loadingMore && <Loader2 className="icon-md animate-spin" />}
                Load more
              </button>
            </div>
          )}
        </>
      )}
        </>
      )}
      </div>
    </div>
  );
}
