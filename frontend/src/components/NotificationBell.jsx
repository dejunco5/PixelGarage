import { useState, useEffect, useCallback } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import {
  Bell, Award, Target, Flame, Gem, Heart, AlarmClock, CheckCheck, Trash2,
  Loader2, ScanLine, Route as RouteIcon, KeyRound, Palette, Sparkles, Radio,
  MousePointerClick, Upload, Key, Car, Milestone,
} from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { NOTIF_REFRESH_EVENT } from "@/lib/notifications";
import {
  Popover, PopoverTrigger, PopoverContent,
} from "@/components/ui/popover";
import {
  Drawer, DrawerTrigger, DrawerContent, DrawerHeader, DrawerTitle,
} from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";

const ICONS = {
  Award, Target, Flame, Gem, Heart, AlarmClock, ScanLine, Route: RouteIcon,
  KeyRound, Palette, Sparkles, Radio, MousePointerClick, Upload, Key, Car,
  Milestone, Bell,
};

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

export default function NotificationBell() {
  const { user } = useAuth();
  const confirm = useConfirm();
  const isMobile = useIsMobile();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const [items, setItems] = useState(null);

  const isReal = user && !user.is_guest;

  const fetchCount = useCallback(() => {
    if (!isReal) return;
    api.get("/notifications/count").then(({ data }) => setUnread(data.unread || 0)).catch(() => {});
  }, [isReal]);

  const fetchList = useCallback(() => {
    if (!isReal) return;
    setItems(null);
    api
      .get("/notifications")
      .then(({ data }) => {
        setItems(data.items || []);
        setUnread(data.unread || 0);
      })
      .catch(() => setItems([]));
  }, [isReal]);

  useEffect(() => {
    fetchCount();
    window.addEventListener(NOTIF_REFRESH_EVENT, fetchCount);
    // Lightweight background poll so the bell lights up while the user is idle.
    const id = setInterval(() => {
      if (document.visibilityState === "visible") fetchCount();
    }, 60000);
    return () => {
      window.removeEventListener(NOTIF_REFRESH_EVENT, fetchCount);
      clearInterval(id);
    };
  }, [fetchCount, location.pathname]);

  useEffect(() => {
    if (open) fetchList();
  }, [open, fetchList]);

  const onItemClick = async (n) => {
    if (!n.read) {
      setItems((prev) => prev.map((x) => (x.id === n.id ? { ...x, read: true } : x)));
      setUnread((u) => Math.max(0, u - 1));
      api.post(`/notifications/${n.id}/read`).catch(() => {});
    }
    if (n.link) {
      setOpen(false);
      navigate(n.link);
    }
  };

  const markAllRead = async () => {
    setItems((prev) => (prev || []).map((x) => ({ ...x, read: true })));
    setUnread(0);
    await api.post("/notifications/read-all").catch(() => {});
  };

  const clearAll = async () => {
    const ok = await confirm({
      title: "Clear all notifications?",
      description: "This will permanently remove all of your notifications. This can't be undone.",
      confirmText: "Clear all",
    });
    if (!ok) return;
    setItems([]);
    setUnread(0);
    await api.delete("/notifications").catch(() => {});
  };

  if (!isReal) return null;

  const trigger = (
    <button
      data-testid="notif-bell-btn"
      title="Notifications"
      className="relative flex h-9 w-9 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
    >
      <Bell className="h-4 w-4" />
      {unread > 0 && (
        <span
          data-testid="notif-unread-badge"
          className="absolute -right-1.5 -top-1.5 flex h-5 min-w-[1.25rem] items-center justify-center rounded-full border-2 border-card bg-destructive px-1 font-fredoka text-[10px] font-bold text-destructive-foreground"
        >
          {unread > 99 ? "99+" : unread}
        </span>
      )}
    </button>
  );

  const header = (
    <div className="flex items-center justify-between gap-2 border-b-2 border-border px-4 py-3">
      <h3 className="font-fredoka text-base font-bold text-foreground">Notifications</h3>
      <div className="flex items-center gap-1">
        <button
          data-testid="notif-mark-all-read"
          onClick={markAllRead}
          disabled={!items || items.every((x) => x.read)}
          title="Mark all as read"
          className="flex items-center gap-1 rounded-lg px-2 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted hover:text-foreground disabled:opacity-40"
        >
          <CheckCheck className="h-3.5 w-3.5" /> Read
        </button>
        <button
          data-testid="notif-clear-all"
          onClick={clearAll}
          disabled={!items || items.length === 0}
          title="Clear all"
          className="flex items-center gap-1 rounded-lg px-2 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-destructive hover:text-destructive-foreground disabled:opacity-40"
        >
          <Trash2 className="h-3.5 w-3.5" /> Clear
        </button>
      </div>
    </div>
  );

  const listContent =
    items === null ? (
      <div className="flex h-28 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-primary" />
      </div>
    ) : items.length === 0 ? (
      <div
        data-testid="notif-empty"
        className="flex flex-col items-center gap-2 px-4 py-12 text-center"
      >
        <Bell className="h-8 w-8 text-muted-foreground/50" />
        <p className="font-fredoka text-sm font-semibold text-foreground">All caught up</p>
        <p className="font-nunito text-xs text-muted-foreground">
          Badges, quests and spotlights will show up here.
        </p>
      </div>
    ) : (
      <ul className="flex flex-col">
        {items.map((n) => {
          const Icon = ICONS[n.icon] || Bell;
          return (
            <li key={n.id}>
              <button
                data-testid={`notif-item-${n.id}`}
                data-read={n.read ? "true" : "false"}
                onClick={() => onItemClick(n)}
                className={`flex w-full items-start gap-3 border-b border-border/60 px-4 py-3 text-left transition-colors hover:bg-muted/60 ${
                  n.read ? "" : "bg-primary/5"
                }`}
              >
                <span
                  className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                    n.read ? "bg-muted text-muted-foreground" : "bg-primary/15 text-primary"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-center gap-2">
                    <span className="flex-1 truncate font-fredoka text-sm font-semibold text-foreground">
                      {n.title}
                    </span>
                    {!n.read && (
                      <span className="h-2 w-2 shrink-0 rounded-full bg-primary" aria-label="unread" />
                    )}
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
              </button>
            </li>
          );
        })}
      </ul>
    );

  if (isMobile) {
    return (
      <Drawer open={open} onOpenChange={setOpen}>
        <DrawerTrigger asChild>{trigger}</DrawerTrigger>
        <DrawerContent data-no-ptr data-testid="notif-panel" className="max-h-[85vh] font-nunito">
          <DrawerHeader className="p-0">
            <DrawerTitle className="sr-only">Notifications</DrawerTitle>
            {header}
          </DrawerHeader>
          <div data-no-ptr className="min-h-0 flex-1 overflow-y-auto overscroll-contain">{listContent}</div>
        </DrawerContent>
      </Drawer>
    );
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>{trigger}</PopoverTrigger>
      <PopoverContent
        align="end"
        data-testid="notif-panel"
        className="w-[22rem] max-w-[calc(100vw-1.5rem)] rounded-2xl border-2 border-border p-0 font-nunito"
      >
        {header}
        <div className="max-h-[24rem] overflow-y-auto">{listContent}</div>
      </PopoverContent>
    </Popover>
  );
}
