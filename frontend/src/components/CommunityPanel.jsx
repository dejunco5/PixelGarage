import { createPortal } from "react-dom";
import { useState, useEffect, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  TrendingUp, Shapes, Trophy, Zap, Gauge, Gem, MapPin, CalendarPlus,
  Route as RouteIcon, Users, Layers, Compass, Award, User, Flame, Sticker, Palette, Heart, Target, PartyPopper,
} from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import RoutePreview from "@/components/RoutePreview";
import CommunityActivity from "@/components/CommunityActivity";
import { SkeletonStatGrid, SkeletonRows } from "@/components/Skeleton";
import CommunityVehicleInfo from "@/components/CommunityVehicleInfo";
import useSpotlightPrefetch from "@/hooks/useSpotlightPrefetch";
import { formatDistance } from "@/lib/routeUtils";
import { ROUTE_TAG_MAP } from "@/lib/routeTags";
import { traitLabel } from "@/lib/vehicleTraits";
import { RANK_STYLE } from "@/lib/tier";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";
import { FILTER_STYLES, isTechnical } from "@/components/StylePicker";
import RarityBadge from "@/components/RarityBadge";
import { useAuth } from "@/context/AuthContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";

const LB_TABS = [
  { id: "collectors", label: "Collectors", Icon: Layers, unit: "rides" },
  { id: "explorers", label: "Explorers", Icon: Compass, distance: true },
  { id: "diverse", label: "Most Diverse", Icon: Shapes, unit: "makes" },
  { id: "spotters", label: "Brand Spotters", Icon: Sticker, unit: "liveries", singular: "livery" },
  { id: "quests", label: "Questers", Icon: Target, unit: "quests", singular: "quest" },
  { id: "badges", label: "Badges", Icon: Award, unit: "badges" },
];

const STYLE_MAP = Object.fromEntries(FILTER_STYLES.map((s) => [s.id, s]));

// Style trends: fold the Technical looks into one "technical" row (matches the feed filter).
const groupTrends = (styles) => {
  const merged = {};
  styles.forEach((st) => {
    const id = isTechnical(st.id) ? "technical" : st.id;
    merged[id] = (merged[id] || 0) + st.count;
  });
  return Object.entries(merged).map(([id, count]) => ({ id, count })).sort((a, b) => b.count - a.count);
};

function StatCard({ Icon, label, value, sub, testid }) {
  return (
    <div
      data-testid={testid}
      className="flex flex-col gap-1 rounded-xl border-2 border-border bg-card p-3 transition-transform hover:-translate-y-0.5"
    >
      <div className="flex items-center gap-1.5">
        <Icon className="h-4 w-4 shrink-0 text-primary" />
        <span className="truncate font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
          {label}
        </span>
      </div>
      <p className="truncate font-fredoka text-lg font-bold leading-tight text-foreground">{value}</p>
      {sub ? (
        <p className="truncate font-vt323 text-[11px] uppercase tracking-wider text-secondary">{sub}</p>
      ) : (
        <p className="font-vt323 text-[11px]">&nbsp;</p>
      )}
    </div>
  );
}

export default function CommunityPanel({ onVibeClick, onTraitClick, onTypeClick, onStyleClick }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { openRoute } = useRouteDrawer();
  const myId = user?.user_id;
  const [stats, setStats] = useState(null);
  const [boards, setBoards] = useState(null);
  const [seasonal, setSeasonal] = useState(null);
  const [rarest, setRarest] = useState([]);
  const [topHearts, setTopHearts] = useState([]);
  const [typeCounts, setTypeCounts] = useState(null);
  const [styleTrends, setStyleTrends] = useState(null);
  const [tab, setTab] = useState("collectors");
  const [searchParams] = useSearchParams();
  const rarestRef = useRef(null);
  const lovedRef = useRef(null);
  const leaderboardRef = useRef(null);
  const seasonalRef = useRef(null);
  const lastPanelKey = useRef(null);
  const [flash, setFlash] = useState(null);
  const [preview, setPreview] = useState(null);
  const [previewSpotlight, setPreviewSpotlight] = useState(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewFailed, setPreviewFailed] = useState(null); // id whose record failed to load

  // Open a spotlight vehicle's info page (shown once its record loads). Only the latest pick wins.
  // A record preloaded on hover/focus/touch is shown at once; a failed preload loads normally.
  const previewReq = useRef(0);
  const prefetch = useSpotlightPrefetch();
  const openVehicle = (id) => {
    const token = ++previewReq.current;
    const cached = prefetch.take(id);
    setPreview(cached?.data || null);
    setPreviewSpotlight(null);
    setPreviewFailed(null);
    setPreviewOpen(true);
    if (!cached?.data) {
      const load = () => api.get(`/public/scan/${id}`).then(({ data }) => data);
      (cached?.promise ? cached.promise.catch(load) : load())
        .then((data) => token === previewReq.current && setPreview(data))
        .catch(() => token === previewReq.current && setPreviewFailed(id));
    }
    api
      .get(`/community/spotlight-flags?ids=${id}`)
      .then(({ data }) => token === previewReq.current && setPreviewSpotlight(data[id] || null))
      .catch(() => {});
  };

  useEffect(() => {
    api.get("/community/stats").then(({ data }) => setStats(data)).catch(() => setStats({}));
    api.get("/community/leaderboards").then(({ data }) => setBoards(data)).catch(() => setBoards({}));
    api.get("/community/seasonal-leaderboard").then(({ data }) => setSeasonal(data.active || null)).catch(() => setSeasonal(null));
    api.get("/community/rarest?limit=5").then(({ data }) => setRarest(data || [])).catch(() => setRarest([]));
    api.get("/community/top-hearts?limit=6").then(({ data }) => setTopHearts(data || [])).catch(() => setTopHearts([]));
    api.get("/feed/type-counts").then(({ data }) => setTypeCounts(data.counts || {})).catch(() => setTypeCounts({}));
    api.get("/community/style-trends").then(({ data }) => setStyleTrends(data || null)).catch(() => setStyleTrends(null));
  }, []);

  // Scroll-spy for section-nav pills removed along with the shortcut pills.

  // Jump to a spotlight section when arriving via a spotlight pill
  // (?panel=rarest|loved). A per-click nonce (?t=) lets it re-center even when
  // you're already on this page or click the same pill again. When coming from
  // the Feed view the Discover panel is momentarily hidden (display:none), so
  // we retry until the target element is actually visible before scrolling.
  useEffect(() => {
    const panel = searchParams.get("panel");
    if (!panel) return;
    // Optionally activate a specific leaderboard tab.
    const lb = searchParams.get("lb");
    if (panel === "leaderboards" && lb && LB_TABS.some((t) => t.id === lb)) setTab(lb);
    const key = `${panel}:${lb || ""}:${searchParams.get("t") || ""}`;
    if (lastPanelKey.current === key) return;
    const ready =
      (panel === "rarest" && rarest.length) ||
      (panel === "loved" && topHearts.length) ||
      (panel === "seasonal" && !!seasonal) ||
      (panel === "leaderboards" && !!boards);
    if (!ready) return;
    lastPanelKey.current = key;

    let tries = 0;
    let raf = 0;
    let flashTimer = 0;
    const refFor = { rarest: rarestRef, loved: lovedRef, leaderboards: leaderboardRef, seasonal: seasonalRef };
    const attempt = () => {
      const el = (refFor[panel] || rarestRef).current;
      // offsetParent is null while the panel is display:none (Feed view).
      if (el && el.offsetParent !== null) {
        el.scrollIntoView({ behavior: "smooth", block: panel === "leaderboards" ? "start" : "center" });
        setFlash(panel);
        flashTimer = setTimeout(() => setFlash(null), 2400);
        return;
      }
      if (tries++ < 30) raf = requestAnimationFrame(attempt);
    };
    attempt();
    return () => {
      cancelAnimationFrame(raf);
      clearTimeout(flashTimer);
    };
  }, [searchParams, rarest, topHearts, boards, seasonal]);

  // Deep-link from a "Spotlight" notification: center + flash the exact vehicle tile.
  // Re-runs whenever the focusTile param changes (so it works even when already on
  // this page), and owns its own poller that survives re-renders from late-loading
  // sections (rarest, topHearts, leaderboards, ads) growing the page. Polls for the
  // tile, then keeps re-centering until it's within 120px of viewport center.
  const focusTile = searchParams.get("focusTile");
  const focusKind = searchParams.get("focusKind");
  // Include the per-click nonce (?t=) so re-clicking the same spotlight
  // notification/pill re-centers and re-flashes the tile even when the id
  // and kind haven't changed.
  const focusNonce = searchParams.get("t");
  useEffect(() => {
    if (!focusTile) return;
    const tile = focusTile;
    // Prefer the section the notification points at (a vehicle can be in BOTH
    // Rarest Finds and Most Loved; querySelector alone would always hit rarest).
    const selectors =
      focusKind === "loved"
        ? [`[data-testid="top-heart-${tile}"]`, `[data-testid="rarest-${tile}"]`]
        : [`[data-testid="rarest-${tile}"]`, `[data-testid="top-heart-${tile}"]`];
    let ticks = 0;
    let highlighted = false;
    const iv = setInterval(() => {
      ticks += 1;
      const el = document.querySelector(selectors[0]) || document.querySelector(selectors[1]);
      if (el && el.offsetParent !== null) {
        if (!highlighted) {
          highlighted = true;
          el.classList.add("card-focus-highlight");
          setTimeout(() => el.classList.remove("card-focus-highlight"), 3200);
        }
        const r = el.getBoundingClientRect();
        const centered = Math.abs(r.top + r.height / 2 - window.innerHeight / 2) < 120;
        if (centered) {
          clearInterval(iv);
          return;
        }
        el.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      if (ticks >= 24) clearInterval(iv); // give up after ~6s
    }, 250);
    return () => clearInterval(iv);
  }, [focusTile, focusKind, focusNonce]);

  const s = stats || {};
  const v = (x) => (x == null ? "—" : x);
  const cards = [
    { testid: "stat-trending-brand", Icon: TrendingUp, label: "Trending Brand",
      value: v(s.trending_brand?.label), sub: s.trending_brand ? `${s.trending_brand.count} this week` : null },
    { testid: "stat-top-type", Icon: Shapes, label: "Top Type",
      value: v(s.top_style?.label), sub: s.top_style ? `${s.top_style.count} spotted` : null },
    { testid: "stat-top-model", Icon: Trophy, label: "Most Collected",
      value: v(s.top_model?.label), sub: s.top_model ? `${s.top_model.count} collected` : null },
    { testid: "stat-total-scans", Icon: Zap, label: "Artworks", value: v(s.total_scans) },
    { testid: "stat-distance", Icon: Gauge, label: "Distance Driven",
      value: s.total_distance_km != null ? formatDistance(s.total_distance_km) : "—" },
    { testid: "stat-top-color", Icon: Palette, label: "Top Color",
      value: v(s.top_color?.label), sub: s.top_color ? `${s.top_color.count} spotted` : null },
    { testid: "stat-places", Icon: MapPin, label: "Places", value: v(s.places) },
    { testid: "stat-new-week", Icon: CalendarPlus, label: "New This Week", value: v(s.new_this_week) },
    { testid: "stat-longest", Icon: RouteIcon, label: "Longest Route",
      value: s.longest_route ? formatDistance(s.longest_route.distance_km) : "—",
      sub: s.longest_route ? `${s.longest_route.label} · ${s.longest_route.by || "Anon"}` : null },
    { testid: "stat-drivers", Icon: Users, label: "Drivers", value: v(s.drivers) },
  ];

  const rows = (boards && boards[tab]) || [];
  const communityTypes = typeCounts
    ? VEHICLE_TYPES.map((t) => ({ ...t, count: typeCounts[t.id] || 0 })).filter((t) => t.count > 0)
    : [];
  const sortedTypes = [...communityTypes].sort((a, b) => b.count - a.count);
  const rarestType = communityTypes.reduce((min, t) => (min == null || t.count < min.count ? t : min), null);
  const activeTab = LB_TABS.find((t) => t.id === tab);
  const me = boards?.me?.[tab];
  const meInTop = rows.some((r) => r.user_id === myId);
  const unitLabel = (val) => {
    if (activeTab?.distance) return formatDistance(val);
    const unit =
      val === 1
        ? activeTab?.singular || (activeTab?.unit ? activeTab.unit.replace(/s$/, "") : "")
        : activeTab?.unit || "";
    return `${val} ${unit}`;
  };

  return (
    <section data-testid="community-panel" className="mb-10 card-cozy p-5 sm:p-6">
      <div className="mb-4 flex items-center gap-2">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
          <TrendingUp className="h-4 w-4" />
        </span>
        <h2 className="font-fredoka text-xl font-bold text-foreground">Community Pulse</h2>
      </div>

      {!stats ? (
        <SkeletonStatGrid count={5} />
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {cards.map((c) => (
            <StatCard key={c.testid} {...c} />
          ))}
        </div>
      )}

      {/* Trending vibes — quick discovery of the week's popular route moods */}
      {stats && s.trending_vibes?.length > 0 && (
        <div className="mt-5" data-testid="trending-vibes">
          <div className="mb-2 flex items-center gap-1.5">
            <Flame className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
              Trending vibes this week
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            {s.trending_vibes.map((v) => (
              <button
                key={v.tag}
                data-testid={`trending-vibe-${v.tag}`}
                onClick={() => onVibeClick?.(v.tag)}
                className="group flex items-center gap-1.5 rounded-full border-2 border-primary/40 bg-primary/10 px-3 py-1 font-fredoka text-xs font-semibold text-primary transition-transform hover:-translate-y-0.5"
              >
                {ROUTE_TAG_MAP[v.tag] || v.tag}
                <span className="rounded-full bg-primary/20 px-1.5 font-vt323 text-[11px]">{v.count}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Trending traits — quick discovery of the week's popular vehicle traits */}
      {stats && s.trending_traits?.length > 0 && (
        <div className="mt-5" data-testid="trending-traits">
          <div className="mb-2 flex items-center gap-1.5">
            <Sticker className="h-4 w-4 text-secondary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
              Trending traits this week
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            {s.trending_traits.map((t) => (
              <button
                key={t.trait}
                data-testid={`trending-trait-${t.trait}`}
                onClick={() => onTraitClick?.(t.trait)}
                className="group flex items-center gap-1.5 rounded-full border-2 border-secondary/40 bg-secondary/10 px-3 py-1 font-fredoka text-xs font-semibold text-secondary transition-transform hover:-translate-y-0.5"
              >
                {traitLabel(t.trait)}
                <span className="rounded-full bg-secondary/20 px-1.5 font-vt323 text-[11px]">{t.count}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Vehicle types breakdown — community-wide catch counts per type */}
      {communityTypes.length > 0 && (
        <div className="mt-6" data-testid="community-types">
          <div className="mb-2 flex items-center gap-1.5">
            <Shapes className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
              Vehicle types across the community
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            {sortedTypes.map((t) => {
              const isRarest = rarestType && t.id === rarestType.id && communityTypes.length > 1;
              return (
                <button
                  key={t.id}
                  data-testid={`community-type-${t.id}`}
                  onClick={() => onTypeClick?.(t.id)}
                  title={isRarest ? `Rarest type — only ${t.count} in the community` : `${t.count} in the community`}
                  className={`group flex items-center gap-1.5 rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-transform hover:-translate-y-0.5 ${
                    isRarest
                      ? "border-secondary bg-secondary/15 text-secondary"
                      : "border-primary/40 bg-primary/10 text-primary"
                  }`}
                >
                  <t.Icon className="h-3.5 w-3.5" />
                  {t.label}
                  {isRarest && <Gem className="h-3 w-3" />}
                  <span
                    className={`rounded-full px-1.5 font-vt323 text-[11px] ${
                      isRarest ? "bg-secondary/20" : "bg-primary/20"
                    }`}
                  >
                    {t.count}
                  </span>
                </button>
              );
            })}
          </div>
          {rarestType && communityTypes.length > 1 && (
            <p className="mt-2 font-vt323 text-[11px] uppercase tracking-wider text-secondary">
              Rarest type: {rarestType.label} · only {rarestType.count} spotted
            </p>
          )}
        </div>
      )}

      {/* Popular art styles — community-wide artwork counts per style this week */}
      {styleTrends && styleTrends.styles.length > 0 && (
        <div className="mt-6" data-testid="community-style-trends">
          <div className="mb-2 flex items-center gap-1.5">
            <Palette className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
              {styleTrends.window === "week" ? "Popular art styles this week" : "Popular art styles"}
            </span>
          </div>
          <div className="flex flex-col gap-2">
            {groupTrends(styleTrends.styles).map((st, i, rows) => {
              const meta = STYLE_MAP[st.id] || { label: st.id };
              const top = rows[0]?.count || 1;
              const pct = Math.max(Math.round((st.count / top) * 100), 8);
              return (
                <button
                  key={st.id}
                  type="button"
                  data-testid={`style-trend-${st.id}`}
                  onClick={() => onStyleClick?.(st.id)}
                  title={`See ${meta.label} spots in the feed`}
                  className="group flex w-full items-center gap-3 rounded-lg px-1.5 py-1 text-left transition-transform hover:-translate-y-0.5 hover:bg-muted/60"
                >
                  <span
                    className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2 border-border bg-primary/15 font-vt323 text-[10px] font-bold text-primary"
                  >
                    {i + 1}
                  </span>
                  <span className="w-24 shrink-0 truncate font-fredoka text-xs font-semibold text-foreground group-hover:text-primary sm:w-28">
                    {meta.label}
                  </span>
                  <div className="h-3 flex-1 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-primary transition-all duration-500"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <span className="w-10 shrink-0 text-right font-vt323 text-[11px] text-muted-foreground">
                    {st.count}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Rarest finds spotlight */}
      {rarest.length > 0 && (
        <div
          ref={rarestRef}
          className={`mt-6 scroll-mt-[calc(var(--app-header-h)_+_60px)] rounded-2xl transition-shadow duration-500 ${flash === "rarest" ? "ring-4 ring-primary/50 ring-offset-2 ring-offset-background" : ""}`}
          data-testid="rarest-finds"
        >
          <div className="mb-2 flex items-center gap-1.5">
            <Gem className="h-4 w-4 text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
              Rarest finds
            </span>
          </div>
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-5 stagger-children">
            {rarest.map((r) => (
              <button
                key={r.id}
                data-testid={`rarest-${r.id}`}
                onClick={() => openVehicle(r.id)}
                {...prefetch.bind(r.id)}
                title={`${r.make} ${r.model}${r.rarity?.reason ? ` — ${r.rarity.reason}` : ""}`}
                className="group flex flex-col items-center gap-1 rounded-xl border-2 border-border bg-card p-2 transition-transform hover:-translate-y-0.5"
              >
                <img src={mediaUrl(r.sprite_image || r.original_image)} alt={`${r.make} ${r.model}`} className="h-12 w-full object-contain" />
                <span className="line-clamp-1 w-full text-center font-fredoka text-[10px] font-semibold text-foreground">
                  {r.model}
                </span>
                {r.rarity && <RarityBadge rarity={r.rarity} size="xs" />}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Most loved — top hearted vehicles & routes across the community */}
      {topHearts.length > 0 && (
        <div
          ref={lovedRef}
          className={`mt-6 scroll-mt-[calc(var(--app-header-h)_+_60px)] rounded-2xl transition-shadow duration-500 ${flash === "loved" ? "ring-4 ring-primary/50 ring-offset-2 ring-offset-background" : ""}`}
          data-testid="top-hearts"
        >
          <div className="mb-2 flex items-center gap-1.5">
            <Heart className="h-4 w-4 fill-primary text-primary" />
            <span className="font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
              Most loved
            </span>
          </div>
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-6 stagger-children">
            {topHearts.map((t) => (
              <button
                key={`${t.kind}-${t.id}`}
                data-testid={`top-heart-${t.id}`}
                onClick={() =>
                  t.kind === "route" ? openRoute(t.id, { from: "/feed?view=discover" }) : openVehicle(t.id)
                }
                {...(t.kind === "route" ? {} : prefetch.bind(t.id))}
                title={t.label}
                className="group flex flex-col items-center gap-1 rounded-xl border-2 border-border bg-card p-2 transition-transform hover:-translate-y-0.5"
              >
                {t.kind === "route" ? (
                  <div className="h-12 w-full overflow-hidden rounded-md bg-muted">
                    <RoutePreview path={t.path} className="h-full w-full" />
                  </div>
                ) : (
                  <img src={mediaUrl(t.sprite_image || t.original_image)} alt={t.label} className="h-12 w-full object-contain" />
                )}
                <span className="line-clamp-1 w-full text-center font-fredoka text-[10px] font-semibold text-foreground">
                  {t.label}
                </span>
                <span className="flex items-center gap-1 rounded-full bg-primary/15 px-1.5 font-vt323 text-[10px] text-primary">
                  <Heart className="h-2.5 w-2.5 fill-primary" /> {t.hearts}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}

      <CommunityActivity openVehicle={openVehicle} />

      {/* Seasonal leaderboard — only while a holiday window is active */}
      {seasonal && (
        <div
          ref={seasonalRef}
          data-testid="seasonal-leaderboard"
          className={`mt-7 scroll-mt-[calc(var(--app-header-h)_+_60px)] rounded-2xl border-2 border-b-4 border-primary/50 bg-primary/5 p-4 transition-shadow duration-500 ${
            flash === "seasonal" ? "ring-4 ring-primary/50 ring-offset-2 ring-offset-background" : ""
          }`}
        >
          <div className="mb-3 flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-primary/15 text-primary">
              <PartyPopper className="h-4 w-4" />
            </span>
            <div>
              <h3 className="font-fredoka text-lg font-bold leading-tight text-foreground">
                {seasonal.label}
              </h3>
              <p className="font-vt323 text-[11px] uppercase tracking-wider text-secondary">
                Limited-time board · ends when the holiday does
              </p>
            </div>
          </div>
          {seasonal.board.length === 0 ? (
            <p className="py-4 text-center font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
              No entries yet — be the first to top it!
            </p>
          ) : (
            <ol data-testid="seasonal-lb-list" className="flex flex-col gap-1.5">
              {seasonal.board.map((r, i) => {
                const isMe = r.user_id && r.user_id === myId;
                return (
                  <li key={`${r.user_id}-${i}`}>
                    <button
                      data-testid={`seasonal-lb-row-${i}`}
                      onClick={() => r.user_id && navigate(`/u/${r.user_id}`)}
                      disabled={!r.user_id}
                      className={`flex w-full items-center gap-3 rounded-xl border-2 px-3 py-2 text-left transition-transform hover:-translate-y-0.5 disabled:cursor-default ${
                        isMe ? "border-primary bg-primary/10" : "border-border bg-card"
                      }`}
                    >
                      <span
                        className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 font-fredoka text-xs font-bold ${
                          RANK_STYLE[i] || "border-border bg-muted text-muted-foreground"
                        }`}
                      >
                        {i + 1}
                      </span>
                      {r.picture ? (
                        <img src={mediaUrl(r.picture)} alt="" className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[r.avatar_frame] || ""}`} />
                      ) : (
                        <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[r.avatar_frame] || ""}`}>
                          <User className="h-3.5 w-3.5" />
                        </span>
                      )}
                      <span className="min-w-0 flex-1 truncate font-fredoka text-sm font-semibold text-foreground">
                        {r.name}
                        {isMe && <span className="ml-1.5 text-primary">(You)</span>}
                      </span>
                      <span className="shrink-0 font-fredoka text-sm font-bold text-primary">
                        {seasonal.metric === "miles" ? formatDistance(r.value) : r.value}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ol>
          )}
          {seasonal.me && (
            <p data-testid="seasonal-lb-me" className="mt-3 text-center font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">
              You're #{seasonal.me.rank} · {seasonal.metric === "miles" ? formatDistance(seasonal.me.value) : seasonal.me.value}
            </p>
          )}
        </div>
      )}

      {/* Leaderboards */}
      <div
        ref={leaderboardRef}
        className={`mt-7 scroll-mt-[calc(var(--app-header-h)_+_60px)] rounded-2xl transition-shadow duration-500 ${flash === "leaderboards" ? "ring-4 ring-primary/50 ring-offset-2 ring-offset-background" : ""}`}
      >
        <h3 className="mb-3 font-fredoka text-lg font-bold text-foreground">Leaderboards</h3>
        <div className="mb-4 flex flex-wrap gap-2">
          {LB_TABS.map((t) => {
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                data-testid={`lb-tab-${t.id}`}
                onClick={() => setTab(t.id)}
                className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                  active
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-card text-muted-foreground hover:text-foreground"
                }`}
              >
                <t.Icon className="h-3.5 w-3.5" /> {t.label}
              </button>
            );
          })}
        </div>

        {!boards ? (
          <SkeletonRows count={5} />
        ) : rows.length === 0 ? (
          <p className="py-6 text-center font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
            No rankings yet — be the first!
          </p>
        ) : (
          <ol data-testid={`lb-list-${tab}`} className="flex flex-col gap-1.5 stagger-children">
            {rows.map((r, i) => {
              const isMe = r.user_id && r.user_id === myId;
              return (
                <li key={`${r.user_id}-${i}`}>
                  <button
                    data-testid={`lb-row-${tab}-${i}`}
                    onClick={() => r.user_id && navigate(`/u/${r.user_id}`)}
                    disabled={!r.user_id}
                    className={`flex w-full items-center gap-3 rounded-xl border-2 px-3 py-2 text-left transition-transform hover:-translate-y-0.5 disabled:cursor-default ${
                      isMe ? "border-primary bg-primary/10" : "border-border bg-card"
                    }`}
                  >
                    <span
                      className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 font-fredoka text-xs font-bold ${
                        RANK_STYLE[i] || "border-border bg-muted text-muted-foreground"
                      }`}
                    >
                      {i + 1}
                    </span>
                    {r.picture ? (
                      <img src={mediaUrl(r.picture)} alt="" className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[r.avatar_frame] || ""}`} />
                    ) : (
                      <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[r.avatar_frame] || ""}`}>
                        <User className="h-3.5 w-3.5" />
                      </span>
                    )}
                    <span className="min-w-0 flex-1 truncate font-fredoka text-sm font-semibold text-foreground">
                      {r.name}
                      {isMe && <span className="ml-1.5 text-primary">(You)</span>}
                    </span>
                    <span className="shrink-0 font-fredoka text-sm font-bold text-primary">
                      {unitLabel(r.value)}
                    </span>
                  </button>
                </li>
              );
            })}
            {me && !meInTop && (
              <li data-testid={`lb-me-${tab}`} className="mt-1.5 border-t-2 border-dashed border-border pt-2.5">
                <div className="flex w-full items-center gap-3 rounded-xl border-2 border-primary bg-primary/10 px-3 py-2">
                  <span className="flex h-6 min-w-6 shrink-0 items-center justify-center rounded-full border-2 border-primary bg-primary px-1 font-fredoka text-xs font-bold text-primary-foreground">
                    {me.rank}
                  </span>
                  {user?.picture ? (
                    <img src={mediaUrl(user.picture)} alt="" className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[user.avatar_frame] || ""}`} />
                  ) : (
                    <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/20 text-primary ${FRAME_CLASS[user.avatar_frame] || ""}`}>
                      <User className="h-3.5 w-3.5" />
                    </span>
                  )}
                  <span className="min-w-0 flex-1 truncate font-fredoka text-sm font-semibold text-foreground">
                    You
                  </span>
                  <span className="shrink-0 font-fredoka text-sm font-bold text-primary">
                    {unitLabel(me.value)}
                  </span>
                </div>
              </li>
            )}
          </ol>
        )}
      </div>

      {/* Spotlight vehicle — opens its full info page */}
      {previewOpen && preview && (
        <CommunityVehicleInfo
          item={preview}
          spotlight={previewSpotlight}
          onClose={() => setPreviewOpen(false)}
          onDeleted={(id) => {
            setPreviewOpen(false);
            prefetch.drop(id);
            setRarest((list) => list.filter((r) => r.id !== id));
            setTopHearts((list) => list.filter((t) => t.kind === "route" || t.id !== id));
          }}
        />
      )}
      {previewOpen && previewFailed && createPortal(
        <div
          data-testid="spotlight-load-failed"
          role="alertdialog"
          className="card-cozy fixed inset-x-4 bottom-24 z-layer mx-auto flex max-w-sm md:bottom-6 flex-col gap-3 border-l-4 border-primary/60 p-4 shadow-xl"
        >
          <p className="font-nunito text-sm leading-relaxed text-foreground">Couldn&apos;t load this vehicle.</p>
          <div className="flex gap-2">
            <button type="button" data-testid="spotlight-load-retry" onClick={() => openVehicle(previewFailed)} className="btn-ghost-cozy px-4 py-2 text-xs">Try again</button>
            <button type="button" data-testid="spotlight-load-close" onClick={() => setPreviewOpen(false)} className="btn-ghost-cozy px-4 py-2 text-xs">Close</button>
          </div>
        </div>,
        document.body
      )}
    </section>
  );
}
