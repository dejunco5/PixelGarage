import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import {
  ShieldAlert, Users, ShieldCheck, Check, Circle, Archive,
  ArchiveRestore, Inbox, PartyPopper, Flag, Activity, Ban, ShieldQuestion,
  KeyRound, Server, CheckCheck, Rocket, Package, Gauge, Newspaper, Palette, Megaphone,
} from "lucide-react";
import api from "@/lib/api";

// Admin nav, grouped by concern. A `label: null` group renders with no
// section header (used to pin Overview above everything else).
export const TAB_GROUPS = [
  { label: null, tabs: [
      { id: "overview", label: "Overview", Icon: Gauge },
    ] },
  { label: "Community", tabs: [
      { id: "users", label: "Users", Icon: Users },
      { id: "reports", label: "Reports", Icon: Flag },
      { id: "inbox", label: "Inbox", Icon: Inbox },
    ] },
  { label: "Content", tabs: [
      { id: "holidays", label: "Holidays", Icon: PartyPopper },
      { id: "news-sources", label: "News Sources", Icon: Newspaper },
      { id: "art-styles", label: "Art Styles", Icon: Palette },
      { id: "whats-new", label: "What's New", Icon: Megaphone },
    ] },
  { label: "Operations", tabs: [
      { id: "security", label: "Security", Icon: Activity },
      { id: "system", label: "System", Icon: Server },
      { id: "deps", label: "Dependencies", Icon: Package },
    ] },
  { label: "Launch", tabs: [
      { id: "launch", label: "Launch", Icon: Rocket },
    ] },
];

// Inbox kinds that were merged from standalone tabs into one Inbox tab.
// Old bookmarks/links using the pre-merge tab id should still land somewhere sane.
export const LEGACY_TAB_MAP = { dmca: "inbox", contact: "inbox", bug: "inbox" };

export const INBOX_KIND_LABELS = { dmca: "DMCA", contact: "Message", bug: "Bug report", appeal: "Appeal" };

// Human-friendly labels + tone for each security-event type.
export const SECURITY_EVENTS = {
  login_failed: { label: "Failed login", tone: "secondary", Icon: ShieldQuestion },
  login_lockout: { label: "Lockout", tone: "primary", Icon: Ban },
  login_ip_blocked: { label: "IP blocked", tone: "primary", Icon: ShieldAlert },
  security_revoke_all: { label: "Sessions revoked", tone: "primary", Icon: ShieldCheck },
  password_changed: { label: "Password changed", tone: "secondary", Icon: KeyRound },
};

// Particle-effect labels for the calendar view.
export const EFFECT_LABELS = {
  snow: "Snow", confetti: "Confetti", petals: "Petals", embers: "Embers",
  stars: "Stars", clovers: "Clovers", lanterns: "Lanterns", bats: "Bats", none: "None",
};

export const EVENT_STATUSES = [
  { id: "", label: "All" },
  { id: "active", label: "Active" },
  { id: "hidden", label: "Hidden" },
  { id: "cancelled", label: "Cancelled" },
];

export const CATEGORY_LABELS = {
  bug: "Bug report",
  feature: "Feature request",
  question: "General question",
  other: "Other",
};

export const pokeBadge = () => window.dispatchEvent(new Event("admin:refresh-counts"));

export function Badge({ children, tone = "muted" }) {
  const tones = {
    primary: "border-primary/40 bg-primary/10 text-primary",
    secondary: "border-secondary/40 bg-secondary/10 text-secondary",
    destructive: "border-destructive/40 bg-destructive/10 text-destructive",
    muted: "border-border bg-card text-muted-foreground",
  };
  return (
    <span className={`rounded-full border-2 px-2.5 py-0.5 font-vt323 text-[11px] uppercase tracking-wider ${tones[tone]}`}>
      {children}
    </span>
  );
}

export function Sparkline({ data, testid, className = "" }) {
  if (!data || data.length < 2) return null;
  const w = 64, h = 24, pad = 2;
  const max = Math.max(...data), min = Math.min(...data);
  const range = max - min || 1;
  const step = (w - pad * 2) / (data.length - 1);
  const pts = data.map((v, i) => {
    const x = pad + i * step;
    const y = pad + (h - pad * 2) * (1 - (v - min) / range);
    return [x, y];
  });
  const line = pts.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const area = `${line} L${pts[pts.length - 1][0].toFixed(1)},${h - pad} L${pts[0][0].toFixed(1)},${h - pad} Z`;
  const [lx, ly] = pts[pts.length - 1];
  return (
    <svg data-testid={testid} viewBox={`0 0 ${w} ${h}`} className={`overflow-visible ${className}`} aria-hidden="true">
      <path d={area} fill="hsl(var(--primary))" fillOpacity="0.12" />
      <path d={line} fill="none" stroke="hsl(var(--primary))" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      <circle cx={lx} cy={ly} r="2.2" fill="hsl(var(--primary))" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

export function StatCard({ Icon, label, value, testid, trend, onClick, active }) {
  const clickable = typeof onClick === "function";
  return (
    // role/tabIndex are correctly conditional on `clickable` (only ever
    // "button"/0 when onClick exists, undefined otherwise) — eslint's static
    // analysis can't evaluate the ternary to confirm that at lint time
    // (jsx-a11y/no-static-element-interactions, no-noninteractive-tabindex
    // disabled for this file in eslint.config.js).
    <div
      data-testid={testid}
      onClick={onClick}
      role={clickable ? "button" : undefined}
      tabIndex={clickable ? 0 : undefined}
      onKeyDown={clickable ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onClick(); } } : undefined}
      className={`card-cozy flex flex-col gap-2 p-4 lg:flex-row lg:items-center lg:gap-3 ${clickable ? "cursor-pointer transition-colors hover:border-primary/60" : ""} ${active ? "border-primary ring-2 ring-primary/30" : ""}`}
    >
      <div className="flex min-w-0 items-center gap-3">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Icon className="h-5 w-5" />
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-fredoka text-2xl font-bold leading-none text-foreground">{value ?? "—"}</p>
          <p className="mt-1 truncate font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground">{label}</p>
        </div>
      </div>
      {trend && trend.length >= 2 && (
        <span className="lg:ml-auto lg:shrink-0">
          <Sparkline data={trend} className="h-9 w-24 lg:h-6 lg:w-16" testid={testid ? `${testid}-spark` : undefined} />
        </span>
      )}
    </div>
  );
}

export function ItemActions({ item, kind, onChanged }) {
  const [busy, setBusy] = useState(false);
  const act = async (patch) => {
    setBusy(true);
    try {
      const { data } = await api.post(`/admin/${kind}/update`, { id: item.id, ...patch });
      onChanged(data);
      pokeBadge();
    } catch {
      toast.error("Couldn't complete that action. Please try again.");
    } finally {
      setBusy(false);
    }
  };
  const btn = "flex items-center gap-1.5 rounded-lg border-2 px-2.5 py-1.5 font-fredoka text-xs font-semibold transition-colors disabled:opacity-50";
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button
        data-testid={`admin-${kind}-read-${item.id}`}
        disabled={busy}
        onClick={() => act({ read: !item.read })}
        className={`${btn} border-border bg-card text-muted-foreground hover:bg-muted`}
      >
        {item.read ? <Circle className="h-3.5 w-3.5" /> : <Check className="h-3.5 w-3.5" />}
        {item.read ? "Mark unread" : "Mark read"}
      </button>
      <button
        data-testid={`admin-${kind}-archive-${item.id}`}
        disabled={busy}
        onClick={() => act({ archived: !item.archived })}
        className={`${btn} border-border bg-card text-muted-foreground hover:bg-muted`}
      >
        {item.archived ? <ArchiveRestore className="h-3.5 w-3.5" /> : <Archive className="h-3.5 w-3.5" />}
        {item.archived ? "Restore" : "Archive"}
      </button>
    </div>
  );
}

// Shared inbox toolbar (Active/Archived filter + Mark-all-read) for the
// DMCA / Messages / Bug tabs.
export function InboxToolbar({ kind, archived, setArchived, items, onMarkAllRead }) {
  const unread = items.filter((x) => !x.read).length;
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div className="flex rounded-xl border-2 border-border bg-card p-1">
        <button
          data-testid={`admin-${kind}-filter-active`}
          onClick={() => setArchived(false)}
          className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${!archived ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
        >
          <Inbox className="h-3.5 w-3.5" /> Active
        </button>
        <button
          data-testid={`admin-${kind}-filter-archived`}
          onClick={() => setArchived(true)}
          className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${archived ? "bg-primary text-primary-foreground" : "text-muted-foreground"}`}
        >
          <Archive className="h-3.5 w-3.5" /> Archived
        </button>
      </div>
      {!archived && unread > 0 && (
        <button
          data-testid={`admin-${kind}-readall`}
          onClick={onMarkAllRead}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-xs"
        >
          <CheckCheck className="h-4 w-4" /> Mark all as read
        </button>
      )}
    </div>
  );
}

// Self-loading inbox data hook shared by the DMCA / Messages / Bug tabs — each
// tab fetches its own data on mount so no tab can miss a loader.
export function useInbox(kind) {
  const [items, setItems] = useState([]);
  const [archived, setArchived] = useState(false);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async (arch) => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/${kind}?archived=${arch}`);
      if (kind === "dmca") setItems(data.requests || []);
      else if (kind === "bug") setItems(data.reports || []);
      else setItems(data.messages || []);
    } catch {
      const label = kind === "dmca" ? "DMCA requests" : kind === "bug" ? "bug reports" : "messages";
      toast.error(`Couldn't load ${label}`);
    } finally {
      setLoading(false);
    }
  }, [kind]);

  useEffect(() => { load(archived); }, [archived, load]);

  const patchItem = (updated) => {
    setItems((list) => {
      if (Boolean(updated.archived) !== archived) return list.filter((x) => x.id !== updated.id);
      return list.map((x) => (x.id === updated.id ? updated : x));
    });
  };

  const markAllRead = async () => {
    try {
      await api.post(`/admin/${kind}/read-all`);
      setItems((list) => list.map((x) => ({ ...x, read: true })));
      pokeBadge();
      toast.success("Marked all as read");
    } catch {
      toast.error("Couldn't complete that action. Please try again.");
    }
  };

  return { items, archived, setArchived, loading, patchItem, markAllRead };
}
