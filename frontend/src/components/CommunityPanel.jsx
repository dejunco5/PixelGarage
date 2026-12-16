import { createPortal } from "react-dom";
import { TYPE_ICONS } from "@/components/EncyclopediaCard";
import { useState, useEffect, useRef } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  TrendingUp, Shapes, Trophy, Zap, Gauge, Gem, MapPin, Route as RouteIcon, Users, Layers, Compass, Award, Flame, Palette, Heart, Target, PartyPopper, Sparkles, CalendarHeart, PaintBucket, Car,
} from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import RoutePreview from "@/components/RoutePreview";
import CommunityActivity from "@/components/CommunityActivity";
import SceneShowcase from "@/components/SceneShowcase";
import TopEventsRow from "@/components/TopEventsRow";
import { DISCOVER_SECTIONS_CLASS, DiscoverSection, DiscoverGroup, DiscoverChip, DiscoverJumpBar, LeaderboardRow } from "@/components/DiscoverBlocks";
import { CompactCard, VehicleTitle, COMPACT_ROW_CLASS, COMPACT_ROW_ITEM, InfoPill } from "@/components/InfoBlocks";
import { useEventDrawer } from "@/context/EventDrawerContext";

import { CompactThumb } from "@/components/SimilarVehicles";
import { SkeletonStatGrid, SkeletonRows } from "@/components/Skeleton";
import CommunityVehicleInfo from "@/components/CommunityVehicleInfo";
import useSpotlightPrefetch from "@/hooks/useSpotlightPrefetch";
import { formatDistance } from "@/lib/routeUtils";
import { ROUTE_TAG_MAP } from "@/lib/routeTags";
import { traitLabel } from "@/lib/vehicleTraits";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";
import { FILTER_STYLES, isTechnical } from "@/components/StylePicker";
import RarityBadge from "@/components/RarityBadge";
import { useAuth } from "@/context/AuthContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";

// Jump bar shortcuts, in section order (chips only for sections on screen).
const JUMP_SECTIONS = [
  { testid: "discover-leaderboards", label: "Leaderboards", icon: Trophy },
  { testid: "discover-highlights", label: "Highlights", icon: Sparkles },
  { testid: "discover-trending", label: "Trending", icon: TrendingUp },
  { testid: "discover-coming-up", label: "Coming up", icon: CalendarHeart },
  { testid: "discover-numbers", label: "By the numbers", icon: Gauge },
  { testid: "discover-hall-of-fame", label: "Hall of fame", icon: Award },
];

const LB_TABS = [
  { id: "collectors", label: "Collectors", Icon: Layers, unit: "rides" },
  { id: "explorers", label: "Explorers", Icon: Compass, distance: true },
  { id: "diverse", label: "Most Diverse", Icon: Shapes, unit: "makes" },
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

// Event tile thumb: cover, or the striped placeholder event cards use.
function EventThumb({ cover }) {
  return cover ? <img src={mediaUrl(cover)} alt="" loading="lazy" className="h-full w-full object-cover" />
    : <span aria-hidden="true" className="block h-full w-full"
        style={{ backgroundImage: "repeating-linear-gradient(135deg, hsl(var(--primary) / 0.10) 0 12px, transparent 12px 24px)" }} />;
}

function StatCard({ Icon, label, value, sub, testid, onClick, title }) {
  const Tag = onClick ? "button" : "div";
  return (
    <Tag
      type={onClick ? "button" : undefined}
      data-testid={testid}
      onClick={onClick}
      title={title}
      className={`flex flex-col gap-1 rounded-xl border-2 border-border bg-card p-3 text-left transition-transform hover:-translate-y-0.5 ${onClick ? "cursor-pointer hover:border-primary" : ""}`}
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
    </Tag>
  );
}

export default function CommunityPanel({ onVibeClick, onTraitClick, onTypeClick, onStyleClick, onMakeClick, onColorClick }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { openRoute } = useRouteDrawer();
  const { openEvent } = useEventDrawer();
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
    api.get("/community/top-hearts?limit=6&events=true").then(({ data }) => setTopHearts(data || [])).catch(() => setTopHearts([]));
    api.get("/feed/type-counts").then(({ data }) => setTypeCounts(data.counts || {})).catch(() => setTypeCounts({}));
    api.get("/community/style-trends").then(({ data }) => setStyleTrends(data || null)).catch(() => setStyleTrends(null));
  }, []);

  // Scroll-spy for section-nav pills removed along with the shortcut pills.

  // Jump to a spotlight section when arriving via a spotlight pill
  // (?panel=rarest|loved). A per-click nonce (?t=) lets it re-center even when
  // you're already on this page or click the same pill again. When coming from
  // the Feed view the Discover panel is momentarily hidden (display:none), so
  // we retry until the target element is actually visible before scrolling.
  const settleRef = useRef(0);
  const panelRef = useRef(null);
  useEffect(() => () => clearInterval(settleRef.current), []);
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
        const block = panel === "leaderboards" ? "start" : "center";
        el.scrollIntoView({ behavior: "smooth", block });
        setFlash(panel);
        flashTimer = setTimeout(() => setFlash(null), 2400);
        // Sections above (highlights, coming up) load on their own and can push the target down: re-aim for ~4s.
        clearInterval(settleRef.current);
        let n = 0;
        settleRef.current = setInterval(() => {
          const r = el.getBoundingClientRect();
          if (r.top < 0 || r.top > window.innerHeight * 0.6) el.scrollIntoView({ behavior: "smooth", block });
          if (++n >= 8) clearInterval(settleRef.current);
        }, 500);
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

  const communityTypes = typeCounts
    ? VEHICLE_TYPES.map((t) => ({ ...t, count: typeCounts[t.id] || 0 })).filter((t) => t.count > 0)
    : [];
  // Rarest type: fewest spotted, ties A–Z; only meaningful with 2+ types.
  const rarestType = communityTypes.length > 1
    ? [...communityTypes].sort((a, b) => a.count - b.count || a.label.localeCompare(b.label))[0] : null;
  const s = stats || {};
  const v = (x) => (x == null ? "—" : x);
  const cards = [
    { testid: "stat-trending-make", Icon: TrendingUp, label: "Trending Make",
      value: v(s.trending_brand?.label), sub: s.trending_brand ? `${s.trending_brand.count} this week` : null,
      onClick: s.trending_brand && onMakeClick ? () => onMakeClick(s.trending_brand.label) : undefined,
      title: s.trending_brand ? `See ${s.trending_brand.label} vehicles in the feed` : undefined },
    { testid: "stat-trending-color", Icon: PaintBucket, label: "Trending Colour",
      value: s.trending_color?.label ?? null, sub: s.trending_color ? `${s.trending_color.count} this week` : null,
      onClick: s.trending_color && onColorClick ? () => onColorClick(s.trending_color.label) : undefined,
      title: s.trending_color ? `See ${s.trending_color.label} vehicles in the feed` : undefined },
    { testid: "stat-top-type", Icon: (s.top_style && TYPE_ICONS[s.top_style.label]) || Car, label: "Top Type",
      value: v(s.top_style?.label), sub: s.top_style ? `${s.top_style.count} spotted` : null },
    { testid: "stat-top-model", Icon: Trophy, label: "Most Collected",
      value: v(s.top_model?.label), sub: s.top_model ? `${s.top_model.count} collected` : null },
    { testid: "stat-total-scans", Icon: Zap, label: "Artworks", value: v(s.total_scans) },
    { testid: "stat-distance", Icon: Gauge, label: "Distance Driven",
      value: s.total_distance_km != null ? formatDistance(s.total_distance_km) : "—" },
    { testid: "stat-rarest-type", Icon: (rarestType && TYPE_ICONS[rarestType.id]) || Car, label: "Rarest Type",
      value: rarestType?.label ?? null, sub: rarestType ? `only ${rarestType.count} spotted` : null,
      onClick: rarestType && onTypeClick ? () => onTypeClick(rarestType.id) : undefined,
      title: rarestType ? `See ${rarestType.label} vehicles in the feed` : undefined },
    { testid: "stat-top-color", Icon: PaintBucket, label: "Top Colour",
      value: v(s.top_color?.label), sub: s.top_color ? `${s.top_color.count} spotted` : null },
    { testid: "stat-places", Icon: MapPin, label: "Places", value: v(s.places) },
    { testid: "stat-longest", Icon: RouteIcon, label: "Longest Route",
      value: s.longest_route ? formatDistance(s.longest_route.distance_km) : "—",
      sub: s.longest_route ? `${s.longest_route.label} · ${s.longest_route.by || "Anon"}` : null },
    { testid: "stat-drivers", Icon: Users, label: "Drivers", value: v(s.drivers) },
  ];

  const rows = (boards && boards[tab]) || [];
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

  const lbRow = (r, i, value, prefix) => (
    <li key={`${r.user_id}-${i}`}>
      <LeaderboardRow rank={i + 1} picture={r.picture} frame={r.avatar_frame} name={r.name} value={value}
        isMe={Boolean(r.user_id && r.user_id === myId)} onClick={r.user_id ? () => navigate(`/u/${r.user_id}`) : null}
        testid={`${prefix}${i}`} />
    </li>
  );
  const card = (c) => c.value != null && <StatCard key={c.testid} {...c} />;
  const statsOf = (ids) => cards.filter((c) => ids.includes(c.testid) && c.value != null);
  const vehicleStats = statsOf(["stat-top-model", "stat-top-type", "stat-top-color", "stat-rarest-type"]);
  const routeStats = statsOf(["stat-distance", "stat-longest", "stat-places"]);
  const communityStats = statsOf(["stat-total-scans", "stat-drivers"]);
  const trendStats = statsOf(["stat-trending-make", "stat-trending-color"]);
  const grid = "grid grid-cols-2 gap-3 sm:grid-cols-3";

  return (
    <div ref={panelRef} data-testid="community-panel" className={`mb-10 ${DISCOVER_SECTIONS_CLASS}`}>
      <DiscoverJumpBar sections={JUMP_SECTIONS} panelRef={panelRef} />
      {/* 1. Leaderboards: seasonal (while active) first, then the tabbed boards — one row style */}
      <DiscoverSection icon={Trophy} title="Leaderboards" testid="discover-leaderboards" sectionRef={leaderboardRef} flash={flash === "leaderboards"}>
        {seasonal && (
          <DiscoverGroup icon={PartyPopper} title={seasonal.label} testid="seasonal-leaderboard" groupRef={seasonalRef} flash={flash === "seasonal"}>
            <p className="-mt-1 mb-2 font-vt323 text-[11px] uppercase tracking-wider text-secondary">Limited-time board · ends when the holiday does</p>
            {seasonal.board.length === 0 ? (
              <p className="py-4 text-center font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">No entries yet — be the first to top it!</p>
            ) : (
              <ol data-testid="seasonal-lb-list" className="flex flex-col gap-1.5">
                {seasonal.board.map((r, i) => lbRow(r, i, seasonal.metric === "miles" ? formatDistance(r.value) : r.value, "seasonal-lb-row-"))}
                {seasonal.me && !seasonal.board.some((r) => r.user_id === myId) && (
                  <li className="mt-1.5 border-t-2 border-dashed border-border pt-2.5">
                    <LeaderboardRow me rank={seasonal.me.rank} picture={user?.picture} frame={user?.avatar_frame} name="You"
                      value={seasonal.metric === "miles" ? formatDistance(seasonal.me.value) : seasonal.me.value} testid="seasonal-lb-me" />
                  </li>
                )}
              </ol>
            )}
          </DiscoverGroup>
        )}
        <DiscoverGroup testid="discover-leaderboard-tabs">
          <div className="mb-4 flex flex-wrap gap-2">
            {LB_TABS.map((t) => {
              const active = tab === t.id;
              return (
                <button key={t.id} type="button" data-testid={`lb-tab-${t.id}`} onClick={() => setTab(t.id)}
                  className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                    active ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:text-foreground"}`}>
                  <t.Icon className="h-3.5 w-3.5" /> {t.label}
                </button>
              );
            })}
          </div>
          {!boards ? (
            <SkeletonRows count={5} />
          ) : rows.length === 0 ? (
            <p className="py-6 text-center font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">No rankings yet — be the first!</p>
          ) : (
            <ol data-testid={`lb-list-${tab}`} className="flex flex-col gap-1.5 stagger-children">
              {rows.map((r, i) => lbRow(r, i, unitLabel(r.value), `lb-row-${tab}-`))}
              {me && !meInTop && (
                <li data-testid={`lb-me-${tab}`} className="mt-1.5 border-t-2 border-dashed border-border pt-2.5">
                  <LeaderboardRow me rank={me.rank} picture={user?.picture} frame={user?.avatar_frame} name="You" value={unitLabel(me.value)} />
                </li>
              )}
            </ol>
          )}
        </DiscoverGroup>
      </DiscoverSection>

      {/* 2. This week's highlights */}
      <DiscoverSection icon={Sparkles} title="This week's highlights" testid="discover-highlights" hideEmpty>
        <SceneShowcase />
        <CommunityActivity openVehicle={openVehicle} />
      </DiscoverSection>

      {/* 3. Trending this week */}
      {stats && (trendStats.length > 0 || s.trending_vibes?.length > 0 || s.trending_traits?.length > 0 || styleTrends?.styles?.length > 0) && (
        <DiscoverSection icon={TrendingUp} title="Trending this week" testid="discover-trending">
          {trendStats.length > 0 && <DiscoverGroup testid="discover-trending-stats"><div className={grid}>{trendStats.map(card)}</div></DiscoverGroup>}
          {s.trending_vibes?.length > 0 && (
            <DiscoverGroup icon={Flame} title="Trending vibes this week" testid="trending-vibes">
              <div className="flex flex-wrap gap-2">
                {s.trending_vibes.map((t) => (
                  <DiscoverChip key={t.tag} testid={`trending-vibe-${t.tag}`} onClick={() => onVibeClick?.(t.tag)} count={t.count}>
                    {ROUTE_TAG_MAP[t.tag] || t.tag}
                  </DiscoverChip>
                ))}
              </div>
            </DiscoverGroup>
          )}
          {s.trending_traits?.length > 0 && (
            <DiscoverGroup icon={Award} title="Trending traits this week" testid="trending-traits">
              <div className="flex flex-wrap gap-2">
                {s.trending_traits.map((t) => (
                  <DiscoverChip key={t.trait} testid={`trending-trait-${t.trait}`} onClick={() => onTraitClick?.(t.trait)} count={t.count}>
                    {traitLabel(t.trait)}
                  </DiscoverChip>
                ))}
              </div>
            </DiscoverGroup>
          )}
          {styleTrends?.styles?.length > 0 && (
            <DiscoverGroup icon={Palette} title={styleTrends.window === "week" ? "Popular art styles this week" : "Popular art styles"} testid="community-style-trends">
              <div className="flex flex-col gap-2">
                {groupTrends(styleTrends.styles).map((st, i, list) => {
                  const meta = STYLE_MAP[st.id] || { label: st.id };
                  const pct = Math.max(Math.round((st.count / (list[0]?.count || 1)) * 100), 8);
                  return (
                    <button key={st.id} type="button" data-testid={`style-trend-${st.id}`} onClick={() => onStyleClick?.(st.id)}
                      title={`See ${meta.label} spots in the feed`}
                      className="group flex w-full items-center gap-3 rounded-lg px-1.5 py-1 text-left transition-transform hover:-translate-y-0.5 hover:bg-muted/60">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2 border-border bg-primary/15 font-vt323 text-[10px] font-bold text-primary">{i + 1}</span>
                      <span className="w-24 shrink-0 truncate font-fredoka text-xs font-semibold text-foreground group-hover:text-primary sm:w-28">{meta.label}</span>
                      <div className="h-3 flex-1 overflow-hidden rounded-full bg-muted">
                        <div className="h-full rounded-full bg-primary transition-all duration-500" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="w-10 shrink-0 text-right font-vt323 text-[11px] text-muted-foreground">{st.count}</span>
                    </button>
                  );
                })}
              </div>
            </DiscoverGroup>
          )}
        </DiscoverSection>
      )}
      {!stats && <SkeletonStatGrid count={5} />}

      {/* 4. Coming up */}
      <TopEventsRow />

      {/* 5. By the numbers */}
      {stats && (vehicleStats.length > 0 || routeStats.length > 0 || communityStats.length > 0) && (
        <DiscoverSection icon={Gauge} title="By the numbers" testid="discover-numbers">
          {vehicleStats.length > 0 && (
            <DiscoverGroup icon={Layers} title="Vehicles" testid="discover-numbers-vehicles">
              {vehicleStats.length > 0 && <div className={grid}>{vehicleStats.map(card)}</div>}
            </DiscoverGroup>
          )}
          {routeStats.length > 0 && (
            <DiscoverGroup icon={RouteIcon} title="Routes" testid="discover-numbers-routes"><div className={grid}>{routeStats.map(card)}</div></DiscoverGroup>
          )}
          {communityStats.length > 0 && (
            <DiscoverGroup icon={Users} title="Community" testid="discover-numbers-community"><div className={grid}>{communityStats.map(card)}</div></DiscoverGroup>
          )}
        </DiscoverSection>
      )}

      {/* 6. Hall of fame: horizontal rows of shared compact cards */}
      {(rarest.length > 0 || topHearts.length > 0) && (
        <DiscoverSection icon={Award} title="Hall of fame" testid="discover-hall-of-fame">
          {rarest.length > 0 && (
            <DiscoverGroup icon={Gem} title="Rarest finds" testid="rarest-finds" groupRef={rarestRef} flash={flash === "rarest"}>
              <div className={`${COMPACT_ROW_CLASS} stagger-children`}>
                {rarest.map((r) => (
                  <CompactCard key={r.id} testid={`rarest-${r.id}`} onClick={() => openVehicle(r.id)} {...prefetch.bind(r.id)}
                    className={COMPACT_ROW_ITEM} title={<VehicleTitle make={r.make} model={r.model} />}
                    aria-label={`${r.make} ${r.model}${r.rarity?.reason ? ` — ${r.rarity.reason}` : ""}`}
                    thumb={<CompactThumb src={r.sprite_image || r.original_image} alt={`${r.make} ${r.model}`} contain />}>
                    {r.rarity && <span className="block"><RarityBadge rarity={r.rarity} size="sm" /></span>}
                  </CompactCard>
                ))}
              </div>
            </DiscoverGroup>
          )}
          {topHearts.length > 0 && (
            <DiscoverGroup icon={Heart} title="Most loved" testid="top-hearts" groupRef={lovedRef} flash={flash === "loved"}>
              <div className={`${COMPACT_ROW_CLASS} stagger-children`}>
                {topHearts.map((t) => (
                  <CompactCard key={`${t.kind}-${t.id}`} testid={`top-heart-${t.id}`} className={COMPACT_ROW_ITEM}
                    title={t.kind === "vehicle" && (t.make || t.model)
                      ? <VehicleTitle make={t.make} model={t.model} /> : t.label}
                    aria-label={t.kind === "vehicle" ? [t.make, t.model].filter(Boolean).join(" ") || t.label : t.label}
                    onClick={() => (t.kind === "route" ? openRoute(t.id, { from: "/feed?view=discover" })
                      : t.kind === "event" ? openEvent(t.id, { from: "/feed?view=discover" }) : openVehicle(t.id))}
                    {...(t.kind === "vehicle" ? prefetch.bind(t.id) : {})}
                    thumb={t.kind === "route" ? <RoutePreview path={t.path} className="h-full w-full" />
                      : t.kind === "event" ? <EventThumb cover={t.cover_image} />
                      : <CompactThumb src={t.sprite_image || t.original_image} alt={t.label} contain />}>
                    <span className="block"><InfoPill size="sm" tone="primary" icon={Heart}>{t.hearts}</InfoPill></span>
                  </CompactCard>
                ))}
              </div>
            </DiscoverGroup>
          )}
        </DiscoverSection>
      )}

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
            setTopHearts((list) => list.filter((t) => t.kind !== "vehicle" || t.id !== id));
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
    </div>
  );
}
