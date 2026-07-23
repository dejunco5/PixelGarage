import { useState, useEffect, useCallback } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  ShieldAlert, Users, ShieldCheck, MessageSquare, Search, Loader2, Crown, UserCog,
  Trash2, Check, Circle, Archive, ArchiveRestore, CheckCheck, Inbox, Bug, Gem,
  CalendarDays, EyeOff, Eye, Ban, Flag, MapPin, Activity, UserPlus, Heart,
  PartyPopper, ChevronLeft, ChevronRight, AlertTriangle, Sparkles, Globe, Wrench,
  Lock, Unlock,
} from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";

const TABS = [
  { id: "users", label: "Users", Icon: Users },
  { id: "events", label: "Events", Icon: CalendarDays },
  { id: "holidays", label: "Holidays", Icon: PartyPopper },
  { id: "dmca", label: "DMCA requests", Icon: ShieldAlert },
  { id: "contact", label: "Messages", Icon: MessageSquare },
  { id: "bug", label: "Bug reports", Icon: Bug },
];

// Particle-effect labels for the calendar view.
const EFFECT_LABELS = {
  snow: "Snow", confetti: "Confetti", petals: "Petals", embers: "Embers",
  stars: "Stars", clovers: "Clovers", lanterns: "Lanterns", bats: "Bats", none: "None",
};

const EVENT_STATUSES = [
  { id: "", label: "All" },
  { id: "active", label: "Active" },
  { id: "hidden", label: "Hidden" },
  { id: "cancelled", label: "Cancelled" },
];

const CATEGORY_LABELS = {
  bug: "Bug report",
  feature: "Feature request",
  question: "General question",
  other: "Other",
};

const pokeBadge = () => window.dispatchEvent(new Event("admin:refresh-counts"));

function Badge({ children, tone = "muted" }) {
  const tones = {
    primary: "border-primary/40 bg-primary/10 text-primary",
    secondary: "border-secondary/40 bg-secondary/10 text-secondary",
    muted: "border-border bg-card text-muted-foreground",
  };
  return (
    <span className={`rounded-full border-2 px-2.5 py-0.5 font-vt323 text-xs uppercase tracking-wider ${tones[tone]}`}>
      {children}
    </span>
  );
}

function Sparkline({ data, testid, className = "" }) {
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

function StatCard({ Icon, label, value, testid, trend, onClick, active }) {
  const clickable = typeof onClick === "function";
  return (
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
          <p className="mt-1 truncate font-vt323 text-xs uppercase tracking-wider text-muted-foreground">{label}</p>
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

function ItemActions({ item, kind, onChanged }) {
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

export default function AdminPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const confirm = useConfirm();
  const [tab, setTab] = useState("users");
  const [search, setSearch] = useState("");
  const [segment, setSegment] = useState("all");
  const [users, setUsers] = useState([]);
  const [userStats, setUserStats] = useState(null);
  const [dmca, setDmca] = useState([]);
  const [contact, setContact] = useState([]);
  const [bugs, setBugs] = useState([]);
  const [events, setEvents] = useState([]);
  const [eventReports, setEventReports] = useState({});
  const [eventStatus, setEventStatus] = useState("");
  const [busyEvent, setBusyEvent] = useState(null);
  const [archived, setArchived] = useState(false);
  const [loading, setLoading] = useState(false);
  const [busyEmail, setBusyEmail] = useState(null);
  const [holidayCal, setHolidayCal] = useState(null);
  const [calYear, setCalYear] = useState(new Date().getFullYear());
  const [cleanupBusy, setCleanupBusy] = useState(false);
  const [cleanupPreview, setCleanupPreview] = useState(null);

  const setterFor = (kind) => (kind === "dmca" ? setDmca : kind === "bug" ? setBugs : setContact);

  const loadUsers = useCallback(async (q = "", seg = "all") => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/users?search=${encodeURIComponent(q)}&segment=${seg}`);
      setUsers(data.users || []);
    } catch {
      toast.error("Couldn't load users.");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadUserStats = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/user-stats");
      setUserStats(data);
    } catch {
      /* non-blocking: summary just won't render */
    }
  }, []);

  const loadInbox = useCallback(async (kind, arch) => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/${kind}?archived=${arch}`);
      if (kind === "dmca") setDmca(data.requests || []);
      else if (kind === "bug") setBugs(data.reports || []);
      else setContact(data.messages || []);
    } catch {
      const label = kind === "dmca" ? "DMCA requests" : kind === "bug" ? "bug reports" : "messages";
      toast.error(`Couldn't load ${label}`);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadEvents = useCallback(async (status) => {    setLoading(true);
    try {
      const [{ data: evData }, { data: repData }] = await Promise.all([
        api.get(`/admin/events?status=${status}`),
        api.get(`/admin/event-reports?archived=false`),
      ]);
      setEvents(evData.events || []);
      const grouped = {};
      (repData.reports || []).forEach((r) => {
        (grouped[r.event_id] = grouped[r.event_id] || []).push(r);
      });
      setEventReports(grouped);
    } catch {
      toast.error("Couldn't load events.");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHolidayCal = useCallback(async (year) => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/holiday-calendar?year=${year}`);
      setHolidayCal(data);
    } catch {
      toast.error("Couldn't load the holiday calendar.");
    } finally {
      setLoading(false);
    }
  }, []);

  const setEventStatusFor = async (id, status) => {    setBusyEvent(id);
    try {
      await api.post("/admin/events/status", { id, status });
      setEvents((list) => list.map((e) => (e.id === id ? { ...e, status } : e)));
      toast.success(`Event ${status === "active" ? "restored" : status}`);
    } catch {
      toast.error("Couldn't complete that action. Please try again.");
    } finally {
      setBusyEvent(null);
    }
  };

  useEffect(() => {
    if (!user?.is_admin) return;
    if (tab === "users") { loadUsers(search, segment); loadUserStats(); }
    if (tab === "events") loadEvents(eventStatus);
    if (tab === "holidays") loadHolidayCal(calYear);
    if (tab === "dmca") loadInbox("dmca", archived);
    if (tab === "contact") loadInbox("contact", archived);
    if (tab === "bug") loadInbox("bug", archived);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, archived, eventStatus, segment, calYear, user?.is_admin]);

  if (user && !user.is_admin) return <Navigate to="/home" replace />;

  const setLock = async (u, lock) => {
    if (lock) {
      const ok = await confirm({
        title: `Lock ${u.name || u.email}?`,
        description:
          "They'll be signed out immediately and won't be able to log in. Their vehicles, routes and events are hidden from the community until you unlock them. Their data is kept.",
        confirmText: "Lock account",
        destructive: true,
        holdToConfirm: true,
      });
      if (!ok) return;
    }
    setBusyEmail(u.email);
    try {
      const { data } = await api.post(`/admin/users/${lock ? "lock" : "unlock"}`, { email: u.email });
      setUsers((list) => list.map((x) => (x.email === u.email ? data : x)));
      toast.success(lock ? `Locked ${u.email}` : `Unlocked ${u.email}`);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't complete that action. Please try again.");
    } finally {
      setBusyEmail(null);
    }
  };

  const setRole = async (email, grant) => {
    setBusyEmail(email);
    try {
      const { data } = await api.post(`/admin/users/${grant ? "grant" : "revoke"}`, { email });
      setUsers((list) => list.map((u) => (u.email === email ? data : u)));
      toast.success(`${grant ? "Granted" : "Revoked"} admin for ${email}`);
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't complete that action. Please try again.");
    } finally {
      setBusyEmail(null);
    }
  };

  const previewCleanup = async () => {
    setCleanupBusy(true);
    try {
      const { data } = await api.post("/admin/cleanup-demo-accounts?dry_run=true");
      setCleanupPreview(data);
      if (data.account_count === 0) toast.info("Nothing to clean up — no demo or guest accounts found.");
    } catch {
      toast.error("Couldn't run the preview. Please try again.");
    } finally {
      setCleanupBusy(false);
    }
  };

  const runCleanup = async () => {
    const count = cleanupPreview?.account_count ?? 0;
    const ok = await confirm({
      title: "Clean up the database?",
      description: `This permanently removes ${count} guest account${count === 1 ? "" : "s"} and their data, plus any orphaned records shown in the preview. Real users and your founder account are never touched. This can't be undone.`,
      confirmText: "Clean up now",
      destructive: true,
      holdToConfirm: true,
    });
    if (!ok) return;
    setCleanupBusy(true);
    try {
      const { data } = await api.post("/admin/cleanup-demo-accounts?dry_run=false");
      setCleanupPreview(data);
      const removed = Object.values(data.deleted || {}).reduce((a, b) => a + (Number(b) || 0), 0);
      toast.success(`Cleanup complete — removed ${removed} record(s). ${data.remaining_users} user(s) remain.`);
      loadUsers(search, segment);
      loadUserStats();
    } catch {
      toast.error("Cleanup failed. Please try again.");
    } finally {
      setCleanupBusy(false);
    }
  };

  const patchItem = (kind, updated) => {
    const setter = setterFor(kind);
    setter((list) => {
      // If the item's archived state no longer matches the current view, drop it.
      if (Boolean(updated.archived) !== archived) return list.filter((x) => x.id !== updated.id);
      return list.map((x) => (x.id === updated.id ? updated : x));
    });
  };

  const markAllRead = async (kind) => {
    try {
      await api.post(`/admin/${kind}/read-all`);
      setterFor(kind)((list) => list.map((x) => ({ ...x, read: true })));
      pokeBadge();
      toast.success("Marked all as read");
    } catch {
      toast.error("Couldn't complete that action. Please try again.");
    }
  };

  const inboxToolbar = (kind, items) => {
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
            onClick={() => markAllRead(kind)}
            className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-xs"
          >
            <CheckCheck className="h-4 w-4" /> Mark all as read
          </button>
        )}
      </div>
    );
  };

  return (
    <div data-testid="admin-page">
      <div className="mb-3 flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <ShieldCheck className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          Admin
        </h1>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Manage admin roles, and review DMCA takedown requests, contact messages, and bug reports.
        Admins automatically receive Pro privileges.
      </p>

      <div className="mb-6 flex flex-wrap gap-2">
        {TABS.map(({ id, label, Icon }) => (
          <button
            key={id}
            data-testid={`admin-tab-${id}`}
            onClick={() => {
              setArchived(false);
              setTab(id);
            }}
            className={`flex items-center gap-2 rounded-xl border-2 px-4 py-2 font-fredoka text-sm font-semibold transition-colors ${
              tab === id ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex h-40 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
        </div>
      ) : tab === "users" ? (
        <div>
          {userStats && (
            <div data-testid="admin-user-stats" className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              <StatCard testid="admin-stat-registered" Icon={Users} label="Registered" value={userStats.total_users} trend={userStats.trend?.registered} onClick={() => setSegment("all")} active={segment === "all"} />
              <StatCard testid="admin-stat-active-7d" Icon={Activity} label="Active · 7d" value={userStats.active_7d} trend={userStats.trend?.active} />
              <StatCard testid="admin-stat-active-30d" Icon={Activity} label="Active · 30d" value={userStats.active_30d} />
              <StatCard testid="admin-stat-new-30d" Icon={UserPlus} label="New · 30d" value={userStats.new_30d} trend={userStats.trend?.signups} />
              <StatCard testid="admin-stat-admins" Icon={ShieldCheck} label="Admins" value={userStats.admins} onClick={() => setSegment((s) => (s === "admins" ? "all" : "admins"))} active={segment === "admins"} />
              <StatCard testid="admin-stat-pro" Icon={Crown} label="Pro" value={userStats.pro} onClick={() => setSegment((s) => (s === "pro" ? "all" : "pro"))} active={segment === "pro"} />
              <StatCard testid="admin-stat-supporters" Icon={Heart} label="Supporters" value={userStats.supporters} onClick={() => setSegment((s) => (s === "supporters" ? "all" : "supporters"))} active={segment === "supporters"} />
              <StatCard testid="admin-stat-guests" Icon={UserCog} label="Guests online" value={userStats.guests_online} />
            </div>
          )}
          {segment !== "all" && (
            <div data-testid="admin-segment-active" className="mb-4 flex items-center gap-2">
              <span className="font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
                Filtered to {segment === "admins" ? "Admins" : segment === "pro" ? "Pro" : "Supporters"}
              </span>
              <button
                type="button"
                data-testid="admin-segment-clear"
                onClick={() => setSegment("all")}
                className="rounded-lg border-2 border-border bg-card px-2.5 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted"
              >
                Clear filter
              </button>
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loadUsers(search, segment);
            }}
            className="mb-5 flex max-w-md items-center gap-2"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                data-testid="admin-user-search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by email or name…"
                className="w-full rounded-xl border-2 border-border bg-card py-2.5 pl-9 pr-3 font-nunito text-sm text-foreground outline-none focus:border-primary"
              />
            </div>
            <button data-testid="admin-user-search-btn" type="submit" className="btn-ghost-cozy px-4 py-2.5 text-sm">
              Search
            </button>
          </form>

          <div data-testid="admin-users-list" className="flex flex-col gap-2">
            {users.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">No users found.</p>
            ) : (
              users.map((u) => (
                <div
                  key={u.user_id}
                  data-testid={`admin-user-${u.user_id}`}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-border bg-card p-3"
                >
                  <button
                    type="button"
                    data-testid={`admin-user-profile-${u.user_id}`}
                    onClick={() => navigate(`/u/${u.user_id}`)}
                    title="View public profile"
                    className="group flex items-center gap-3 text-left"
                  >
                    {u.picture ? (
                      <img src={u.picture} alt="" className="h-9 w-9 rounded-full object-cover" />
                    ) : (
                      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/15 text-primary">
                        <UserCog className="h-4 w-4" />
                      </span>
                    )}
                    <div className="min-w-0">
                      <p className="font-fredoka text-sm font-semibold text-foreground group-hover:text-primary group-hover:underline">{u.name || "—"}</p>
                      <p className="truncate font-nunito text-xs text-muted-foreground">{u.email}</p>
                    </div>
                  </button>
                  <div className="flex flex-wrap items-center justify-end gap-2">
                    {(u.is_founder || u.is_bootstrap) && (
                      <span
                        data-testid={`admin-founder-badge-${u.user_id}`}
                        className="rounded-full border-2 px-2.5 py-0.5 font-vt323 text-xs uppercase tracking-wider"
                        style={{ borderColor: "rgba(139,92,246,0.5)", background: "rgba(139,92,246,0.12)", color: "#7c3aed" }}
                      >
                        <Gem className="mr-1 inline h-3 w-3 align-[-1px]" />Founder
                      </span>
                    )}
                    {u.is_admin && <Badge tone="primary">Admin</Badge>}
                    {u.is_locked && (
                      <span
                        data-testid={`admin-locked-badge-${u.user_id}`}
                        className="rounded-full border-2 border-destructive/50 bg-destructive/10 px-2.5 py-0.5 font-vt323 text-xs uppercase tracking-wider text-destructive"
                      >
                        <Lock className="mr-1 inline h-3 w-3 align-[-1px]" />Locked
                      </span>
                    )}
                    {u.is_pro && (
                      <Badge tone="secondary">
                        <Crown className="mr-1 inline h-3 w-3 align-[-1px]" />Pro
                      </Badge>
                    )}
                    {!u.is_bootstrap && (u.is_admin ? (
                      <button
                        data-testid={`admin-revoke-${u.user_id}`}
                        onClick={() => setRole(u.email, false)}
                        disabled={busyEmail === u.email}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-3 py-1.5 font-fredoka text-xs font-semibold text-destructive transition-colors hover:bg-destructive hover:text-destructive-foreground disabled:opacity-50"
                      >
                        {busyEmail === u.email ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                        Revoke admin
                      </button>
                    ) : (
                      <button
                        data-testid={`admin-grant-${u.user_id}`}
                        onClick={() => setRole(u.email, true)}
                        disabled={busyEmail === u.email}
                        className="flex items-center gap-1.5 rounded-lg border-2 border-primary/50 bg-primary/10 px-3 py-1.5 font-fredoka text-xs font-semibold text-primary transition-colors hover:bg-primary hover:text-primary-foreground disabled:opacity-50"
                      >
                        {busyEmail === u.email ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ShieldCheck className="h-3.5 w-3.5" />}
                        Make admin
                      </button>
                    ))}
                    {!u.is_bootstrap && !u.is_founder && (
                      <button
                        data-testid={`admin-lock-${u.user_id}`}
                        onClick={() => setLock(u, !u.is_locked)}
                        disabled={busyEmail === u.email}
                        className={`flex items-center gap-1.5 rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors disabled:opacity-50 ${
                          u.is_locked
                            ? "border-primary/50 bg-primary/10 text-primary hover:bg-primary hover:text-primary-foreground"
                            : "border-destructive/50 bg-destructive/10 text-destructive hover:bg-destructive hover:text-destructive-foreground"
                        }`}
                      >
                        {busyEmail === u.email ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : u.is_locked ? (
                          <Unlock className="h-3.5 w-3.5" />
                        ) : (
                          <Lock className="h-3.5 w-3.5" />
                        )}
                        {u.is_locked ? "Unlock" : "Lock"}
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          {/* One-time maintenance: purge the legacy demo account + all guests. */}
          <div data-testid="admin-maintenance" className="card-cozy mt-8 p-5">
            <div className="mb-2 flex items-center gap-2">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-secondary/15 text-secondary">
                <Wrench className="h-4 w-4" />
              </span>
              <h2 className="font-fredoka text-lg font-bold text-foreground">Maintenance</h2>
            </div>
            <p className="mb-4 max-w-2xl font-nunito text-sm text-muted-foreground">
              Clean up the database: removes all guest accounts and their data, plus orphaned
              records whose owning user or target content no longer exists. Real users and your
              founder account are never affected. Preview first to see exactly what will be removed.
            </p>
            <div className="flex flex-wrap gap-2">
              <button
                data-testid="admin-cleanup-preview"
                onClick={previewCleanup}
                disabled={cleanupBusy}
                className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-50"
              >
                {cleanupBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Eye className="h-4 w-4" />}
                Preview cleanup
              </button>
              <button
                data-testid="admin-cleanup-run"
                onClick={runCleanup}
                disabled={cleanupBusy || !cleanupPreview || (!(cleanupPreview.account_count > 0) && Object.keys(cleanupPreview.deleted || {}).length === 0)}
                className="flex items-center gap-2 rounded-xl border-2 border-destructive/50 bg-destructive/10 px-4 py-2 font-fredoka text-sm font-semibold text-destructive transition-colors hover:bg-destructive hover:text-destructive-foreground disabled:opacity-40"
              >
                {cleanupBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
                Clean up now
              </button>
            </div>
            {cleanupPreview && (
              <div data-testid="admin-cleanup-result" className="mt-4 rounded-xl border-2 border-dashed border-border bg-muted/40 p-3">
                <p className="mb-1 font-fredoka text-sm font-semibold text-foreground">
                  {cleanupPreview.dry_run ? "Preview — would remove" : "Done — removed"}: {cleanupPreview.account_count} guest account(s)
                </p>
                {cleanupPreview.accounts?.length > 0 && (
                  <ul className="mb-2 max-h-32 overflow-y-auto font-mono text-xs text-muted-foreground">
                    {cleanupPreview.accounts.map((e) => <li key={e}>{e}</li>)}
                  </ul>
                )}
                {Object.keys(cleanupPreview.deleted || {}).length > 0 && (
                  <ul className="mb-2 grid grid-cols-2 gap-x-4 font-mono text-xs text-muted-foreground sm:grid-cols-3">
                    {Object.entries(cleanupPreview.deleted).map(([k, v]) => (
                      <li key={k}>{k}: <strong>{v}</strong></li>
                    ))}
                  </ul>
                )}
                <p className="font-nunito text-xs text-muted-foreground">
                  Remaining users after {cleanupPreview.dry_run ? "cleanup" : "this run"}: <strong>{cleanupPreview.remaining_users}</strong>
                  {cleanupPreview.dry_run && (cleanupPreview.account_count > 0 || Object.keys(cleanupPreview.deleted || {}).length > 0) && " — click “Clean up now” to confirm."}
                </p>
              </div>
            )}
          </div>
        </div>
      ) : tab === "events" ? (
        <div>
          <div className="mb-4 flex rounded-xl border-2 border-border bg-card p-1">
            {EVENT_STATUSES.map((s) => (
              <button
                key={s.id || "all"}
                data-testid={`admin-events-filter-${s.id || "all"}`}
                onClick={() => setEventStatus(s.id)}
                className={`rounded-lg px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                  eventStatus === s.id ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted"
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
          <div data-testid="admin-events-list" className="flex flex-col gap-3">
            {events.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">No events found.</p>
            ) : (
              events.map((e) => {
                const reports = eventReports[e.id] || [];
                return (
                  <div
                    key={e.id}
                    data-testid={`admin-event-${e.id}`}
                    className={`rounded-xl border-2 bg-card p-4 ${reports.length > 0 ? "border-l-4 border-l-destructive border-border" : "border-border"}`}
                  >
                    <div className="mb-2 flex flex-wrap items-center gap-2">
                      <span className="inline-block h-2.5 w-2.5 rotate-45 rounded-[2px]" style={{ background: "hsl(var(--event-pin))" }} />
                      <Badge tone="secondary">{e.type}</Badge>
                      {e.status !== "active" && <Badge>{e.status}</Badge>}
                      {e.recurrence && e.recurrence !== "none" && <Badge>repeats {e.recurrence}</Badge>}
                      {reports.length > 0 && (
                        <span
                          data-testid={`admin-event-reports-${e.id}`}
                          className="flex items-center gap-1 rounded-full border-2 border-destructive/50 bg-destructive/10 px-2.5 py-0.5 font-vt323 text-xs uppercase tracking-wider text-destructive"
                        >
                          <Flag className="h-3 w-3" /> {reports.length} report{reports.length > 1 ? "s" : ""}
                        </span>
                      )}
                    </div>
                    <p className="font-fredoka text-sm font-semibold text-foreground">{e.title}</p>
                    <p className="mt-0.5 font-nunito text-xs text-muted-foreground">
                      {new Date(e.start_at).toLocaleString(undefined, { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" })}
                      {" · "}by {e.creator_name}
                      {" · "}{e.interested_count} interested
                    </p>
                    <p className="mt-0.5 flex items-center gap-1 font-nunito text-xs text-muted-foreground">
                      <MapPin className="h-3 w-3" /> {e.location?.address || e.location?.name}
                    </p>
                    {reports.length > 0 && (
                      <ul className="mt-2 space-y-1 rounded-lg border-2 border-dashed border-destructive/40 bg-destructive/5 p-2.5">
                        {reports.map((r) => (
                          <li key={r.id} className="font-nunito text-xs text-foreground/80">
                            <span className="text-muted-foreground">{r.created_at?.slice(0, 10)}:</span> {r.reason || "(no reason given)"}
                          </li>
                        ))}
                      </ul>
                    )}
                    <div className="mt-3 flex flex-wrap gap-2 border-t-2 border-dashed border-border pt-3">
                      {e.status === "active" ? (
                        <>
                          <button
                            data-testid={`admin-event-hide-${e.id}`}
                            disabled={busyEvent === e.id}
                            onClick={() => setEventStatusFor(e.id, "hidden")}
                            className="flex items-center gap-1.5 rounded-lg border-2 border-border bg-card px-2.5 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground hover:bg-muted disabled:opacity-50"
                          >
                            <EyeOff className="h-3.5 w-3.5" /> Hide
                          </button>
                          <button
                            data-testid={`admin-event-cancel-${e.id}`}
                            disabled={busyEvent === e.id}
                            onClick={() => setEventStatusFor(e.id, "cancelled")}
                            className="flex items-center gap-1.5 rounded-lg border-2 border-destructive/50 bg-destructive/10 px-2.5 py-1.5 font-fredoka text-xs font-semibold text-destructive hover:bg-destructive hover:text-destructive-foreground disabled:opacity-50"
                          >
                            <Ban className="h-3.5 w-3.5" /> Cancel
                          </button>
                        </>
                      ) : (
                        <button
                          data-testid={`admin-event-restore-${e.id}`}
                          disabled={busyEvent === e.id}
                          onClick={() => setEventStatusFor(e.id, "active")}
                          className="flex items-center gap-1.5 rounded-lg border-2 border-primary/50 bg-primary/10 px-2.5 py-1.5 font-fredoka text-xs font-semibold text-primary hover:bg-primary hover:text-primary-foreground disabled:opacity-50"
                        >
                          <Eye className="h-3.5 w-3.5" /> Restore
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      ) : tab === "holidays" ? (
        <div data-testid="admin-holidays">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <button
                data-testid="admin-holidays-prev-year"
                onClick={() => setCalYear((y) => y - 1)}
                className="flex h-9 w-9 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted"
                aria-label="Previous year"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span data-testid="admin-holidays-year" className="min-w-[4rem] text-center font-fredoka text-xl font-bold text-foreground">
                {calYear}
              </span>
              <button
                data-testid="admin-holidays-next-year"
                onClick={() => setCalYear((y) => y + 1)}
                className="flex h-9 w-9 items-center justify-center rounded-lg border-2 border-border bg-card text-muted-foreground hover:bg-muted"
                aria-label="Next year"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
              {calYear !== new Date().getFullYear() && (
                <button
                  data-testid="admin-holidays-today"
                  onClick={() => setCalYear(new Date().getFullYear())}
                  className="ml-1 rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground hover:bg-muted"
                >
                  This year
                </button>
              )}
            </div>
            <p className="font-nunito text-xs text-muted-foreground">
              Windows resolve from the season tables and refresh automatically each year.
            </p>
          </div>

          {holidayCal?.coverage?.needs_refresh && (
            <div
              data-testid="admin-holidays-coverage-warning"
              className="mb-5 flex items-start gap-3 rounded-xl border-2 border-secondary/50 bg-secondary/10 p-4"
            >
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-secondary" />
              <p className="font-nunito text-sm text-foreground">
                Variable-holiday date tables only cover through <strong>{holidayCal.coverage.coverage_until}</strong>.
                Extend <span className="font-mono text-xs">backend/holidays.py</span> with the next years' dates
                (Lunar New Year, Diwali, Eid, Holi, Mid-Autumn, Carnival) to keep them accurate.
              </p>
            </div>
          )}

          <div data-testid="admin-holidays-list" className="flex flex-col gap-3">
            {!holidayCal?.holidays?.length ? (
              <p className="font-nunito text-sm text-muted-foreground">No holidays to show.</p>
            ) : (
              holidayCal.holidays.map((h) => {
                const isActive = h.id === holidayCal.active_id;
                return (
                  <div
                    key={h.id}
                    data-testid={`admin-holiday-${h.id}`}
                    className={`rounded-xl border-2 bg-card p-4 ${isActive ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-fredoka text-sm font-bold text-foreground">{h.label}</span>
                      {isActive && (
                        <span
                          data-testid={`admin-holiday-active-${h.id}`}
                          className="flex items-center gap-1 rounded-full border-2 border-primary/50 bg-primary/10 px-2.5 py-0.5 font-vt323 text-xs uppercase tracking-wider text-primary"
                        >
                          <Sparkles className="h-3 w-3" /> Live now
                        </span>
                      )}
                      <Badge tone={h.type === "variable" ? "secondary" : "muted"}>{h.type}</Badge>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 font-nunito text-xs text-muted-foreground">
                      <span className="flex items-center gap-1.5 text-foreground">
                        <CalendarDays className="h-3.5 w-3.5 text-primary" />
                        {h.known ? (
                          <span className="font-semibold">{h.start_label} – {h.end_label}</span>
                        ) : (
                          <span className="italic">Dates TBD — table needs refresh</span>
                        )}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Globe className="h-3.5 w-3.5" /> {h.region}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Sparkles className="h-3.5 w-3.5" /> {EFFECT_LABELS[h.effect] || h.effect}
                      </span>
                      <span className="rounded-md border border-border bg-muted/50 px-1.5 py-0.5 font-mono text-[11px]">
                        priority #{h.priority}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
          <p className="mt-4 font-nunito text-xs text-muted-foreground">
            When windows overlap, the theme with the lower priority number auto-applies for all users
            (badges are still awarded for every matching holiday).
          </p>
        </div>
      ) : tab === "dmca" ? (
        <div>
          {inboxToolbar("dmca", dmca)}
          <div data-testid="admin-dmca-list" className="flex flex-col gap-3">
            {dmca.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">
                {archived ? "No archived requests." : "No DMCA requests yet."}
              </p>
            ) : (
              dmca.map((r) => (
                <div
                  key={r.id}
                  data-testid={`admin-dmca-item-${r.id}`}
                  className={`rounded-xl border-2 bg-card p-4 ${!r.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {!r.read && <Badge tone="primary">New</Badge>}
                    <span className="font-mono text-xs text-muted-foreground">{r.id}</span>
                    <span className="font-nunito text-xs text-muted-foreground">{r.created_at?.slice(0, 16).replace("T", " ")}</span>
                  </div>
                  <p className="font-fredoka text-sm font-semibold text-foreground">
                    {r.name} <span className="font-normal text-muted-foreground">· {r.email}</span>
                  </p>
                  <p className="mt-2 font-nunito text-sm text-foreground"><strong>Work:</strong> {r.copyrighted_work}</p>
                  <p className="mt-1 break-all font-nunito text-sm text-foreground"><strong>URL:</strong> {r.infringing_url}</p>
                  {r.description && <p className="mt-1 font-nunito text-sm text-muted-foreground">{r.description}</p>}
                  <div className="mt-3 border-t-2 border-dashed border-border pt-3">
                    <ItemActions item={r} kind="dmca" onChanged={(u) => patchItem("dmca", u)} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      ) : tab === "contact" ? (
        <div>
          {inboxToolbar("contact", contact)}
          <div data-testid="admin-contact-list" className="flex flex-col gap-3">
            {contact.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">
                {archived ? "No archived messages." : "No messages yet."}
              </p>
            ) : (
              contact.map((m) => (
                <div
                  key={m.id}
                  data-testid={`admin-contact-item-${m.id}`}
                  className={`rounded-xl border-2 bg-card p-4 ${!m.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {!m.read && <Badge tone="primary">New</Badge>}
                    <Badge tone="secondary">{CATEGORY_LABELS[m.category] || m.category}</Badge>
                    <span className="font-nunito text-xs text-muted-foreground">{m.created_at?.slice(0, 16).replace("T", " ")}</span>
                  </div>
                  <p className="font-fredoka text-sm font-semibold text-foreground">{m.subject}</p>
                  <p className="font-nunito text-xs text-muted-foreground">{m.name} · {m.email}</p>
                  <p className="mt-2 whitespace-pre-line font-nunito text-sm text-foreground">{m.message}</p>
                  <div className="mt-3 border-t-2 border-dashed border-border pt-3">
                    <ItemActions item={m} kind="contact" onChanged={(u) => patchItem("contact", u)} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      ) : (
        <div>
          {inboxToolbar("bug", bugs)}
          <div data-testid="admin-bug-list" className="flex flex-col gap-3">
            {bugs.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">
                {archived ? "No archived bug reports." : "No bug reports yet."}
              </p>
            ) : (
              bugs.map((b) => (
                <div
                  key={b.id}
                  data-testid={`admin-bug-item-${b.id}`}
                  className={`rounded-xl border-2 bg-card p-4 ${!b.read ? "border-l-4 border-l-primary border-border" : "border-border"}`}
                >
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    {!b.read && <Badge tone="primary">New</Badge>}
                    <span className="font-mono text-xs text-muted-foreground">{b.id}</span>
                    <span className="font-nunito text-xs text-muted-foreground">{b.created_at?.slice(0, 16).replace("T", " ")}</span>
                  </div>
                  <p className="font-fredoka text-sm font-semibold text-foreground">{b.summary}</p>
                  <p className="font-nunito text-xs text-muted-foreground">{b.name} · {b.email}</p>
                  <p className="mt-2 whitespace-pre-line font-nunito text-sm text-foreground"><strong>Steps:</strong> {b.steps}</p>
                  {b.where && <p className="mt-1 break-all font-nunito text-sm text-muted-foreground"><strong>Where:</strong> {b.where}</p>}
                  {b.environment && <p className="mt-1 font-nunito text-sm text-muted-foreground"><strong>Environment:</strong> {b.environment}</p>}
                  {b.context && Object.keys(b.context).length > 0 && (
                    <div data-testid={`admin-bug-context-${b.id}`} className="mt-2 rounded-lg border-2 border-dashed border-border bg-muted/40 p-2.5">
                      <p className="mb-1 font-vt323 text-xs uppercase tracking-wider text-muted-foreground">Auto-captured</p>
                      <dl className="grid gap-0.5 font-mono text-xs text-muted-foreground">
                        {Object.entries(b.context).map(([k, v]) => (
                          <div key={k} className="flex gap-2">
                            <dt className="shrink-0 text-foreground">{k}:</dt>
                            <dd className="break-all">{v}</dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  )}
                  <div className="mt-3 border-t-2 border-dashed border-border pt-3">
                    <ItemActions item={b} kind="bug" onChanged={(u) => patchItem("bug", u)} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
