import { useState, useEffect, useCallback, useRef, cloneElement } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import {
  Bell, Award, Target, Flame, Gem, Heart, Trophy, Crown, AlarmClock, CheckCheck, Trash2,
  Loader2, ScanLine, Route as RouteIcon, KeyRound, Palette, Sparkles, Radio,
  MousePointerClick, Upload, Key, Car, Milestone, Circle, CircleDot, Calendar, MapPinCheck, Camera, MessageCircle, AtSign, Megaphone,
  UserPlus, TrendingUp, ChevronRight,
} from "lucide-react";
import api from "@/lib/api";
import { SkeletonRows } from "@/components/Skeleton";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { NOTIF_REFRESH_EVENT } from "@/lib/notifications";
import { registerServiceWorker } from "@/lib/push";
import {
  Popover, PopoverTrigger, PopoverContent,
} from "@/components/ui/popover";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle,
} from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { useEventDrawer } from "@/context/EventDrawerContext";

const ICONS = {
  Award, Target, Flame, Gem, Heart, Trophy, Crown, AlarmClock, ScanLine, Route: RouteIcon,
  KeyRound, Palette, Sparkles, Radio, MousePointerClick, Upload, Key, Car,
  Milestone, Bell, Calendar, MapPinCheck, Camera, MessageCircle, AtSign, Megaphone, UserPlus, TrendingUp,
};

// Filter chips -> backend `type` param (comma list). "all" sends nothing.
const FILTERS = [
  { key: "all", label: "All", type: "" },
  { key: "reaction", label: "Reactions", type: "reaction" },
  { key: "follow", label: "Followers", type: "follow" },
  { key: "spotlight", label: "Spotlights", type: "spotlight,trending" },  // "trending" = legacy route notifications (no longer sent)
  { key: "leaderboard", label: "Leaderboard", type: "leaderboard" },
  { key: "badge", label: "Badges", type: "badge" },
  { key: "quest", label: "Quests", type: "quest" },
  { key: "streak", label: "Streaks", type: "streak,streak_risk" },
  { key: "app_update", label: "App updates", type: "app_update" },
  { key: "digest", label: "Recap", type: "digest" },
  { key: "supporter", label: "Supporter", type: "supporter" },
];

const PAGE = 20;
const SWIPE_THRESHOLD = 84;
const HINT_KEY = "pg-notif-swipe-hint-seen";
// Re-show the swipe hint for drivers who haven't opened notifications in a week.
const HINT_TTL = 7 * 24 * 60 * 60 * 1000;
// Persist which date sections the driver collapsed, across opens/sessions.
const COLLAPSE_KEY = "pg-notif-collapsed";

function timeAgo(iso) {
  const d = new Date(iso);
  const s = Math.floor((Date.now() - d.getTime()) / 1000);
  if (s < 60) return "just now";
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const days = Math.floor(h / 24);
  if (days < 7) return `${days}d ago`;
  return d.toLocaleDateString();
}

// Split a chronological list into Today / This week / Earlier buckets.
function groupByDate(items) {
  const now = new Date();
  const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const weekAgo = new Date(startToday);
  weekAgo.setDate(weekAgo.getDate() - 6); // last 7 days incl. today
  const buckets = [
    { key: "today", label: "Today", items: [] },
    { key: "week", label: "This week", items: [] },
    { key: "earlier", label: "Earlier", items: [] },
  ];
  items.forEach((n) => {
    const d = new Date(n.created_at);
    if (d >= startToday) buckets[0].items.push(n);
    else if (d >= weekAgo) buckets[1].items.push(n);
    else buckets[2].items.push(n);
  });
  return buckets.filter((b) => b.items.length > 0);
}

// A single notification row. On mobile it supports swipe gestures:
//   swipe RIGHT  -> dismiss (delete)
//   swipe LEFT   -> toggle read/unread
function NotificationRow({ n, hint, onOpen, onToggle, onDismiss }) {
  const Icon = ICONS[n.icon] || Bell;
  const [dx, setDx] = useState(0);
  const [dragging, setDragging] = useState(false);
  const [removing, setRemoving] = useState(false);
  const rowRef = useRef(null);
  const state = useRef({ x: 0, y: 0, active: false, dir: null, dx: 0 });
  const suppressClick = useRef(0);
  const cb = useRef({});
  cb.current = { n, onToggle, onDismiss };

  useEffect(() => {
    const el = rowRef.current;
    if (!el) return undefined;

    const start = (e) => {
      const t = e.touches[0];
      state.current = { x: t.clientX, y: t.clientY, active: true, dir: null, dx: 0 };
    };
    const move = (e) => {
      const s = state.current;
      if (!s.active) return;
      const t = e.touches[0];
      const dxr = t.clientX - s.x;
      const dyr = t.clientY - s.y;
      if (!s.dir && (Math.abs(dxr) > 8 || Math.abs(dyr) > 8)) {
        s.dir = Math.abs(dxr) > Math.abs(dyr) ? "h" : "v";
        if (s.dir === "h") setDragging(true);
      }
      if (s.dir === "h") {
        e.preventDefault(); // block vertical scroll while swiping sideways
        s.dx = dxr;
        setDx(dxr);
      }
    };
    const end = () => {
      const s = state.current;
      if (!s.active) return;
      s.active = false;
      setDragging(false);
      const d = s.dx;
      if (s.dir === "h" && Math.abs(d) > 8) {
        suppressClick.current = Date.now();
      }
      if (s.dir === "h") {
        if (d >= SWIPE_THRESHOLD) {
          // swipe right -> dismiss
          setRemoving(true);
          setDx((el.offsetWidth || 400) + 40);
          setTimeout(() => cb.current.onDismiss(cb.current.n), 180);
          return;
        }
        if (d <= -SWIPE_THRESHOLD) {
          // swipe left -> toggle read/unread
          cb.current.onToggle(cb.current.n);
        }
      }
      setDx(0);
    };

    el.addEventListener("touchstart", start, { passive: false });
    el.addEventListener("touchmove", move, { passive: false });
    el.addEventListener("touchend", end);
    el.addEventListener("touchcancel", end);
    return () => {
      el.removeEventListener("touchstart", start);
      el.removeEventListener("touchmove", move);
      el.removeEventListener("touchend", end);
      el.removeEventListener("touchcancel", end);
    };
  }, []);

  const handleClick = () => {
    if (Date.now() - suppressClick.current < 350) return;
    onOpen(n);
  };

  const useInline = dragging || dx !== 0 || removing;
  const showHint = hint && !useInline;

  return (
    <li className="relative overflow-hidden">
      {/* Behind the row: revealed as it slides. Right-swipe reveals the LEFT (dismiss)
          layer; left-swipe reveals the RIGHT (read/unread) layer. */}
      <div className="pointer-events-none absolute inset-0 flex items-stretch justify-between">
        <div className="flex items-center gap-1.5 bg-destructive px-4 font-fredoka text-xs font-bold text-destructive-foreground">
          <Trash2 className="h-4 w-4" /> Dismiss
        </div>
        <div className="flex items-center gap-1.5 bg-primary px-4 font-fredoka text-xs font-bold text-primary-foreground">
          {n.read ? <CircleDot className="h-4 w-4" /> : <Circle className="h-4 w-4" />}
          {n.read ? "Unread" : "Read"}
        </div>
      </div>

      <div
        ref={rowRef}
        data-testid={`notif-item-${n.id}`}
        data-read={n.read ? "true" : "false"}
        role="button"
        tabIndex={0}
        onClick={handleClick}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            onOpen(n);
          }
        }}
        style={{
          transform: useInline ? `translateX(${dx}px)` : undefined,
          transition: dragging ? "none" : undefined,
          touchAction: "pan-y",
        }}
        className={`relative z-10 flex w-full cursor-pointer items-start gap-3 border-b border-l-4 border-border/60 bg-card px-4 py-3 text-left transition-transform duration-200 hover:bg-muted ${
          n.read ? "border-l-transparent" : "border-l-primary"
        } ${showHint ? "animate-swipe-hint" : ""}`}
      >
        <span
          className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
            n.read ? "bg-muted text-muted-foreground" : "bg-primary/15 text-primary"
          }`}
        >
          <Icon className="h-4 w-4" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block break-words font-fredoka text-sm font-semibold text-foreground">
            {n.title}
          </span>
          {n.body && (
            <span className="mt-0.5 block font-nunito text-xs leading-snug text-muted-foreground">
              {n.body}
            </span>
          )}
          <span className="mt-1 block font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground/70">
            {timeAgo(n.created_at)}
          </span>
        </span>
        <button
          data-testid={`notif-toggle-${n.id}`}
          data-read={n.read ? "true" : "false"}
          onClick={(e) => {
            e.stopPropagation();
            onToggle(n);
          }}
          title={n.read ? "Mark as unread" : "Mark as read"}
          aria-label={n.read ? "Mark as unread" : "Mark as read"}
          className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        >
          {n.read ? <Circle className="h-3.5 w-3.5" /> : <CircleDot className="h-4 w-4 text-primary" />}
        </button>
      </div>
    </li>
  );
}

export default function NotificationBell() {
  const { user } = useAuth();
  const confirm = useConfirm();
  const isMobile = useIsMobile();
  const navigate = useNavigate();
  const { openRoute } = useRouteDrawer();
  const { openEvent } = useEventDrawer();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const [countReady, setCountReady] = useState(false);
  const [items, setItems] = useState(null);
  const [total, setTotal] = useState(0);
  const [filter, setFilter] = useState("all");
  const [loadingMore, setLoadingMore] = useState(false);
  const [byType, setByType] = useState({});
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(COLLAPSE_KEY)) || {};
    } catch {
      return {};
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(COLLAPSE_KEY, JSON.stringify(collapsed));
    } catch {
      /* ignore quota / private-mode errors */
    }
  }, [collapsed]);

  // Lock background scroll while the desktop/landscape popover is open.
  // NOTE: we deliberately do NOT set overflow:hidden on <html>. Doing so turns
  // the document element into a broken clipping context and corrupts Radix/
  // Floating-UI collision detection — the popover then flips far above the
  // sticky header when the page is scrolled (rendered as if at scroll 0).
  // Desktop: body overflow:hidden is enough. iOS (the scroller is <html>):
  // we block background touch-scroll with a passive:false touchmove guard that
  // still allows every touch inside the panel (list scroll, filter bar, pills,
  // swipe gestures — nothing is intercepted, unlike react-remove-scroll).
  useEffect(() => {
    if (isMobile || !open || typeof document === "undefined") return undefined;
    const html = document.documentElement;
    const body = document.body;
    const prev = { bodyOv: body.style.overflow, pr: body.style.paddingRight };
    const scrollbar = window.innerWidth - html.clientWidth;
    body.style.overflow = "hidden";
    if (scrollbar > 0) body.style.paddingRight = `${scrollbar}px`;
    const blockBg = (e) => {
      if (!e.target.closest?.("[data-testid=notif-panel]")) e.preventDefault();
    };
    document.addEventListener("touchmove", blockBg, { passive: false });
    return () => {
      body.style.overflow = prev.bodyOv;
      body.style.paddingRight = prev.pr;
      document.removeEventListener("touchmove", blockBg, { passive: false });
    };
  }, [open, isMobile]);
  const [hint, setHint] = useState(false);

  const isReal = user && !user.is_guest;
  // The bell badge counts only unread items that arrived since the drawer was last opened;
  // individual items keep their own read/unread state inside the drawer.
  const seenKey = `pg_notif_seen_${user?.user_id || "anon"}`;
  const [seenBase, setSeenBase] = useState(() => Number(localStorage.getItem(seenKey) || 0));
  useEffect(() => {
    setSeenBase(Number(localStorage.getItem(seenKey) || 0));
  }, [seenKey]);
  useEffect(() => {
    if (countReady && (open || unread < seenBase)) {
      localStorage.setItem(seenKey, String(unread));
      setSeenBase(unread);
    }
  }, [open, unread, seenBase, seenKey, countReady]);
  const badgeCount = open ? 0 : Math.max(0, unread - seenBase);

  useEffect(() => {
    if (isReal) registerServiceWorker();
  }, [isReal]);

  const fetchCount = useCallback(() => {
    if (!isReal) return;
    api
      .get("/notifications/count")
      .then(({ data }) => {
        setUnread(data.unread || 0);
        setByType(data.by_type || {});
        setCountReady(true);
      })
      .catch(() => {});
  }, [isReal]);

  const unreadForFilter = (f) => {
    if (f.key === "all") return unread;
    return f.type.split(",").reduce((sum, t) => sum + (byType[t.trim()] || 0), 0);
  };

  const load = useCallback(
    async (offset) => {
      if (!isReal) return;
      const reset = offset === 0;
      if (reset) setItems(null);
      else setLoadingMore(true);
      const type = FILTERS.find((f) => f.key === filter)?.type || "";
      try {
        const { data } = await api.get("/notifications", {
          params: { offset, limit: PAGE, ...(type ? { type } : {}) },
        });
        setTotal(data.total || 0);
        setUnread(data.unread || 0);
        setItems((prev) => (reset ? data.items || [] : [...(prev || []), ...(data.items || [])]));
      } catch {
        if (reset) setItems([]);
      } finally {
        setLoadingMore(false);
      }
    },
    [isReal, filter]
  );

  useEffect(() => {
    fetchCount();
    window.addEventListener(NOTIF_REFRESH_EVENT, fetchCount);
    const id = setInterval(() => {
      if (document.visibilityState === "visible") fetchCount();
    }, 60000);
    return () => {
      window.removeEventListener(NOTIF_REFRESH_EVENT, fetchCount);
      clearInterval(id);
    };
  }, [fetchCount, location.pathname]);

  useEffect(() => {
    if (open) load(0);
  }, [open, load]);

  // First time the drawer opens on mobile — or the first open after being away
  // for a while — play a one-shot swipe hint. Every open records the timestamp
  // so "away for a while" is measured from the last time notifications were seen.
  useEffect(() => {
    if (!open || !isMobile) return undefined;
    const last = Number(localStorage.getItem(HINT_KEY) || 0);
    const away = !last || Date.now() - last >= HINT_TTL;
    localStorage.setItem(HINT_KEY, String(Date.now()));
    if (!away) {
      setHint(false);
      return undefined;
    }
    setHint(true);
    const t = setTimeout(() => setHint(false), 2600);
    return () => {
      clearTimeout(t);
      setHint(false);
    };
  }, [open, isMobile]);

  const onItemClick = async (n) => {
    if (!n.read) {
      setItems((prev) => prev.map((x) => (x.id === n.id ? { ...x, read: true } : x)));
      setUnread((u) => Math.max(0, u - 1));
      setByType((prev) => ({ ...prev, [n.type]: Math.max(0, (prev[n.type] || 0) - 1) }));
      api.post(`/notifications/${n.id}/read`).catch(() => {});
    }
    if (n.link) {
      setOpen(false);
      const routeMatch = /^\/routes\/(?!new(?:$|\?|\/))([^/?#]+)/.exec(n.link);
      const eventMatch = /^\/events\/([^/?#]+)/.exec(n.link);
      if (routeMatch) {
        openRoute(routeMatch[1]);
      } else if (eventMatch && n.link.includes("photo=")) {
        navigate(n.link); // photo deep link: the event page opens that photo with its comments
      } else if (eventMatch) {
        openEvent(eventMatch[1]);
      } else if (n.link.includes("panel=") || n.link.includes("focusTile=") || n.link.includes("focusScene=")) {
        // Add a per-click nonce so the Discover section re-centers/re-flashes
        // even if the user is already on that page / clicks the same
        // notification again.
        const sep = n.link.includes("?") ? "&" : "?";
        navigate(`${n.link}${sep}t=${Date.now()}`);
      } else {
        navigate(n.link);
      }
    }
  };

  const toggleRead = async (n) => {
    const newRead = !n.read;
    const delta = newRead ? -1 : 1;
    setItems((prev) => prev.map((x) => (x.id === n.id ? { ...x, read: newRead } : x)));
    setUnread((u) => Math.max(0, u + delta));
    setByType((prev) => ({ ...prev, [n.type]: Math.max(0, (prev[n.type] || 0) + delta) }));
    api.post(`/notifications/${n.id}/${newRead ? "read" : "unread"}`).catch(() => {});
  };

  const dismissOne = async (n) => {
    setItems((prev) => (prev || []).filter((x) => x.id !== n.id));
    setTotal((t) => Math.max(0, t - 1));
    if (!n.read) {
      setUnread((u) => Math.max(0, u - 1));
      setByType((prev) => ({ ...prev, [n.type]: Math.max(0, (prev[n.type] || 0) - 1) }));
    }
    api.delete(`/notifications/${n.id}`).catch(() => {});
  };

  const markAllRead = async () => {
    setItems((prev) => (prev || []).map((x) => ({ ...x, read: true })));
    setUnread(0);
    setByType({});
    await api.post("/notifications/read-all").catch(() => {});
  };

  // Mark every unread item within one date section (Today / This week / Earlier).
  const markGroupRead = (groupItems) => {
    const unreadItems = groupItems.filter((x) => !x.read);
    if (unreadItems.length === 0) return;
    const ids = new Set(unreadItems.map((x) => x.id));
    setItems((prev) => (prev || []).map((x) => (ids.has(x.id) ? { ...x, read: true } : x)));
    setUnread((u) => Math.max(0, u - unreadItems.length));
    setByType((prev) => {
      const next = { ...prev };
      unreadItems.forEach((x) => {
        next[x.type] = Math.max(0, (next[x.type] || 0) - 1);
      });
      return next;
    });
    unreadItems.forEach((x) => api.post(`/notifications/${x.id}/read`).catch(() => {}));
  };

  const clearAll = async () => {
    const ok = await confirm({
      title: "Clear all notifications?",
      description: "This will permanently remove all of your notifications. This can't be undone.",
      confirmText: "Clear all",
    });
    if (!ok) return;
    setItems([]);
    setTotal(0);
    setUnread(0);
    setByType({});
    await api.delete("/notifications").catch(() => {});
  };

  // Dismiss every notification within one date section at once.
  const clearGroup = async (groupItems, label) => {
    const ok = await confirm({
      title: `Clear "${label}" notifications?`,
      description: "This removes every notification in this section. This can't be undone.",
      confirmText: "Clear",
    });
    if (!ok) return;
    const ids = new Set(groupItems.map((x) => x.id));
    const unreadInGroup = groupItems.filter((x) => !x.read);
    setItems((prev) => (prev || []).filter((x) => !ids.has(x.id)));
    setTotal((t) => Math.max(0, t - groupItems.length));
    if (unreadInGroup.length) {
      setUnread((u) => Math.max(0, u - unreadInGroup.length));
      setByType((prev) => {
        const next = { ...prev };
        unreadInGroup.forEach((x) => {
          next[x.type] = Math.max(0, (next[x.type] || 0) - 1);
        });
        return next;
      });
    }
    groupItems.forEach((x) => api.delete(`/notifications/${x.id}`).catch(() => {}));
  };

  if (!isReal) return null;

  const trigger = (
    <button
      data-testid="notif-bell-btn"
      title="Notifications"
      className="relative flex h-10 w-10 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
    >
      <Bell className="h-4 w-4" />
      {badgeCount > 0 && (
        <span
          data-testid="notif-unread-badge"
          className="absolute -right-1.5 -top-1.5 flex h-5 min-w-[1.25rem] items-center justify-center rounded-full border-2 border-card bg-destructive px-1 font-fredoka text-[10px] font-bold text-destructive-foreground"
        >
          {badgeCount > 99 ? "99+" : badgeCount}
        </span>
      )}
    </button>
  );

  const header = (
    <div className="flex shrink-0 items-center justify-between gap-2 border-b-2 border-border px-4 py-3">
      <h3 className="font-fredoka text-base font-bold text-foreground">Notifications</h3>
      <div className="flex items-center gap-1">
        <button
          data-testid="notif-mark-all-read"
          onClick={markAllRead}
          disabled={unread === 0}
          title="Mark all as read"
          className="flex items-center gap-1 rounded-lg px-2 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted hover:text-foreground disabled:opacity-40"
        >
          <CheckCheck className="h-3.5 w-3.5" /> Read
        </button>
        <button
          data-testid="notif-clear-all"
          onClick={clearAll}
          disabled={total === 0}
          title="Clear all"
          className="flex items-center gap-1 rounded-lg px-2 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-destructive hover:text-destructive-foreground disabled:opacity-40"
        >
          <Trash2 className="h-3.5 w-3.5" /> Clear
        </button>
      </div>
    </div>
  );

  const filterBar = (
    <div
      data-testid="notif-filter-bar"
      className="flex shrink-0 gap-1.5 overflow-x-auto border-b-2 border-border px-3 py-2 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
    >
      {FILTERS.map((f) => {
        const active = filter === f.key;
        const n = unreadForFilter(f);
        return (
          <button
            key={f.key}
            data-testid={`notif-filter-${f.key}`}
            onClick={() => setFilter(f.key)}
            className={`flex shrink-0 items-center gap-1.5 rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors ${
              active
                ? "border-primary bg-primary/15 text-primary"
                : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            {f.label}
            {n > 0 && (
              <span
                data-testid={`notif-filter-count-${f.key}`}
                className={`flex h-4 min-w-[1rem] items-center justify-center rounded-full px-1 font-fredoka text-[10px] font-bold ${
                  active ? "bg-primary text-primary-foreground" : "bg-destructive text-destructive-foreground"
                }`}
              >
                {n > 99 ? "99+" : n}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );

  const firstId = items && items[0] ? items[0].id : null;

  const listContent =
    items === null ? (
      <div className="p-2"><SkeletonRows count={4} /></div>
    ) : items.length === 0 ? (
      <div
        data-testid="notif-empty"
        className="flex flex-col items-center gap-2 px-4 py-12 text-center"
      >
        <Bell className="h-8 w-8 text-muted-foreground/50" />
        <p className="font-fredoka text-sm font-semibold text-foreground">
          {filter === "all" ? "All caught up" : "Nothing here yet"}
        </p>
        <p className="font-nunito text-xs text-muted-foreground">
          {filter === "all"
            ? "Badges, quests and spotlights will show up here."
            : "No notifications in this category."}
        </p>
      </div>
    ) : (
      <>
        {groupByDate(items).map((group) => {
          const isCollapsed = !!collapsed[group.key];
          const groupUnread = group.items.filter((x) => !x.read).length;
          return (
            <div key={group.key} data-testid={`notif-group-${group.key}`}>
              <div className="sticky top-0 z-20 flex w-full items-center gap-2 bg-card px-4 py-1.5 backdrop-blur">
                <button
                  type="button"
                  data-testid={`notif-group-toggle-${group.key}`}
                  aria-expanded={!isCollapsed}
                  onClick={() =>
                    setCollapsed((c) => ({ ...c, [group.key]: !c[group.key] }))
                  }
                  className="flex min-w-0 flex-1 items-center gap-2 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground transition-colors hover:text-foreground"
                >
                  <ChevronRight
                    className={`h-3 w-3 shrink-0 transition-transform duration-200 ${
                      isCollapsed ? "" : "rotate-90"
                    }`}
                  />
                  <span>{group.label}</span>
                  <span
                    data-testid={`notif-group-count-${group.key}`}
                    className="flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-muted px-1 font-fredoka text-[10px] font-bold text-muted-foreground"
                  >
                    {group.items.length}
                  </span>
                  {groupUnread === 0 && (
                    <span
                      data-testid={`notif-group-allread-${group.key}`}
                      title="All read"
                      className="flex items-center gap-0.5 text-primary/70"
                    >
                      <CheckCheck className="h-3.5 w-3.5" />
                    </span>
                  )}
                </button>
                {groupUnread > 0 && (
                  <button
                    type="button"
                    data-testid={`notif-group-read-${group.key}`}
                    onClick={() => markGroupRead(group.items)}
                    title={`Mark ${group.label} as read`}
                    aria-label={`Mark ${group.label} as read`}
                    className="flex shrink-0 items-center gap-1 rounded-lg px-2 py-0.5 font-fredoka text-[10px] font-semibold uppercase tracking-wide text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                  >
                    <CheckCheck className="h-3.5 w-3.5" /> Read
                  </button>
                )}
                <button
                  type="button"
                  data-testid={`notif-group-clear-${group.key}`}
                  onClick={() => clearGroup(group.items, group.label)}
                  title={`Clear ${group.label}`}
                  aria-label={`Clear ${group.label}`}
                  className="flex shrink-0 items-center gap-1 rounded-lg px-2 py-0.5 font-fredoka text-[10px] font-semibold uppercase tracking-wide text-muted-foreground transition-colors hover:bg-destructive hover:text-destructive-foreground"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Clear
                </button>
              </div>
              {!isCollapsed && (
                <ul className="flex flex-col">
                  {group.items.map((n) => (
                    <NotificationRow
                      key={n.id}
                      n={n}
                      hint={hint && n.id === firstId}
                      onOpen={onItemClick}
                      onToggle={toggleRead}
                      onDismiss={dismissOne}
                    />
                  ))}
                </ul>
              )}
            </div>
          );
        })}
        {items.length < total && (
          <div className="p-3">
            <button
              data-testid="notif-load-more"
              onClick={() => load(items.length)}
              disabled={loadingMore}
              className="flex w-full items-center justify-center gap-2 rounded-xl border-2 border-border bg-card py-2 font-fredoka text-xs font-semibold text-foreground transition-colors hover:bg-muted disabled:opacity-50"
            >
              {loadingMore ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                `Load more (${total - items.length})`
              )}
            </button>
          </div>
        )}
      </>
    );

  if (isMobile) {
    return (
      <>
        {cloneElement(trigger, { onClick: () => setOpen(true) })}
        <Drawer open={open} onOpenChange={setOpen}>
          <DrawerContent data-no-ptr data-testid="notif-panel" className="max-h-[85vh] font-nunito">
            <DrawerHeader className="p-0">
              <DrawerTitle className="sr-only">Notifications</DrawerTitle>
              {header}
              {filterBar}
            </DrawerHeader>
            <div data-no-ptr className="min-h-0 flex-1 overflow-y-auto overscroll-contain pb-8">
              {listContent}
            </div>
          </DrawerContent>
        </Drawer>
      </>
    );
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>{trigger}</PopoverTrigger>
      <PopoverContent
        align="end"
        data-testid="notif-panel"
        className="flex max-h-[min(32rem,var(--radix-popover-content-available-height))] w-[22rem] max-w-[calc(100vw-1.5rem)] flex-col overflow-hidden overscroll-contain rounded-2xl border-2 border-border p-0 font-nunito"
      >
        {header}
        {filterBar}
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain pb-4">{listContent}</div>
      </PopoverContent>
    </Popover>
  );
}
