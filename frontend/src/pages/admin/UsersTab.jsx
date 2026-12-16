import { ROLE_PILL, SUPPORTER_PILL } from "@/components/TierPills";
import { SectionHeading } from "@/components/SectionHeading";
import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Users, Activity, UserPlus, ShieldCheck, Heart, UserCog, Gem,
  Lock, Unlock, Search, Loader2, Trash2, UserX, Wrench, Eye, KeyRound,
} from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { Badge, StatCard } from "./shared";

export default function UsersTab() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const confirm = useConfirm();
  const [search, setSearch] = useState("");
  const [segment, setSegment] = useState("all");
  const [users, setUsers] = useState([]);
  const [userStats, setUserStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [busyEmail, setBusyEmail] = useState(null);
  const [cleanupBusy, setCleanupBusy] = useState(false);
  const [cleanupPreview, setCleanupPreview] = useState(null);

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
    } catch { /* non-blocking */ }
  }, []);

  // Reload on segment change only. `search` is intentionally omitted from the
  // deps (the search box has its own submit handler); a segment switch re-runs
  // with the current search term by design — don't add `search` here.
  useEffect(() => { loadUsers(search, segment); loadUserStats(); // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [segment]);

  const setLock = async (u, lock) => {
    if (lock) {
      const ok = await confirm({
        title: `Lock ${u.name || u.email}?`,
        description: "They'll be signed out immediately and won't be able to log in. Their vehicles, routes and events are hidden from the community until you unlock them. Their data is kept.",
        confirmText: "Lock account", destructive: true, holdToConfirm: true,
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
    } finally { setBusyEmail(null); }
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
    } finally { setBusyEmail(null); }
  };

  const setSupporter = async (u, granted) => {
    setBusyEmail(u.email);
    try {
      const { data } = await api.post("/admin/users/supporter", { email: u.email, granted });
      setUsers((list) => list.map((x) => (x.email === u.email ? data : x)));
      toast.success(granted ? `Gave the Supporter badge to ${u.email}` : `Removed the Supporter badge from ${u.email}`);
      loadUserStats();
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't update the Supporter badge. Please try again.");
    } finally { setBusyEmail(null); }
  };

  const deleteUser = async (u) => {
    const ok = await confirm({
      title: `Delete ${u.name || u.email}?`,
      description: "This permanently deletes their account and ALL of their content — vehicles, routes, events, reactions, check-ins and reports. This can't be undone.",
      confirmText: "Delete account", destructive: true, holdToConfirm: true,
    });
    if (!ok) return;
    setBusyEmail(u.email);
    try {
      await api.post("/admin/users/delete", { email: u.email });
      setUsers((list) => list.filter((x) => x.email !== u.email));
      toast.success(`Deleted ${u.email}`);
      loadUserStats();
    } catch (err) {
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === "string" ? detail : "Couldn't delete that account. Please try again.");
    } finally { setBusyEmail(null); }
  };

  const previewCleanup = async () => {
    setCleanupBusy(true);
    try {
      const { data } = await api.post("/admin/cleanup-demo-accounts?dry_run=true");
      setCleanupPreview(data);
      if (data.account_count === 0) toast.info("Nothing to clean up — no demo or guest accounts found.");
    } catch {
      toast.error("Couldn't run the preview. Please try again.");
    } finally { setCleanupBusy(false); }
  };

  const runCleanup = async () => {
    const count = cleanupPreview?.account_count ?? 0;
    const ok = await confirm({
      title: "Clean up the database?",
      description: `This permanently removes ${count} guest account${count === 1 ? "" : "s"} and their data, plus any orphaned records shown in the preview. Real users and your owner account are never touched. This can't be undone.`,
      confirmText: "Clean up now", destructive: true, holdToConfirm: true,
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
    } finally { setCleanupBusy(false); }
  };

  if (loading) return <div className="flex h-40 items-center justify-center"><Loader2 className="icon-md animate-spin text-muted-foreground" /></div>;
  return (
        <div>
          {userStats && (
            <div data-testid="admin-user-stats" className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              <StatCard testid="admin-stat-registered" Icon={Users} label="Registered" value={userStats.total_users} trend={userStats.trend?.registered} onClick={() => setSegment("all")} active={segment === "all"} />
              <StatCard testid="admin-stat-active-7d" Icon={Activity} label="Active · 7d" value={userStats.active_7d} trend={userStats.trend?.active} />
              <StatCard testid="admin-stat-active-30d" Icon={Activity} label="Active · 30d" value={userStats.active_30d} />
              <StatCard testid="admin-stat-new-30d" Icon={UserPlus} label="New · 30d" value={userStats.new_30d} trend={userStats.trend?.signups} />
              <StatCard testid="admin-stat-admins" Icon={ShieldCheck} label="Admins" value={userStats.admins} onClick={() => setSegment((s) => (s === "admins" ? "all" : "admins"))} active={segment === "admins"} />
              <StatCard testid="admin-stat-own-key" Icon={KeyRound} label="Own AI key" value={userStats.own_key} onClick={() => setSegment((s) => (s === "own_key" ? "all" : "own_key"))} active={segment === "own_key"} />
              <StatCard testid="admin-stat-supporters" Icon={Heart} label="Supporters" value={userStats.supporters} onClick={() => setSegment((s) => (s === "supporters" ? "all" : "supporters"))} active={segment === "supporters"} />
              <StatCard testid="admin-stat-guests" Icon={UserCog} label="Guests online" value={userStats.guests_online} />
            </div>
          )}
          {segment !== "all" && (
            <div data-testid="admin-segment-active" className="mb-4 flex items-center gap-2">
              <span className="font-data text-body text-muted-foreground">
                Filtered to {segment === "admins" ? "Admins" : segment === "own_key" ? "Own AI key" : "Supporters"}
              </span>
              <button
                type="button"
                data-testid="admin-segment-clear"
                onClick={() => setSegment("all")}
                className="btn-ghost-cozy btn-sm"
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
              <Search className="pointer-events-none absolute left-3 top-1/2 icon-md -translate-y-1/2 text-muted-foreground" />
              <input
                data-testid="admin-user-search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by email or name…"
                className="w-full rounded-xl border-2 border-border bg-card py-2.5 pl-9 pr-3 font-nunito text-body text-foreground outline-none focus:border-primary"
              />
            </div>
            <button data-testid="admin-user-search-btn" type="submit" className="btn-ghost-cozy btn-md">
              Search
            </button>
          </form>

          <div data-testid="admin-users-list" className="flex flex-col gap-2">
            {users.length === 0 ? (
              <p className="font-nunito text-body text-muted-foreground">No users found.</p>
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
                      <img src={mediaUrl(u.picture)} alt="" className="h-9 w-9 rounded-full object-cover" />
                    ) : (
                      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/15 text-primary">
                        <UserCog className="icon-md" />
                      </span>
                    )}
                    <div className="min-w-0">
                      <p className="font-fredoka text-body font-semibold text-foreground group-hover:text-primary group-hover:underline">{u.name || "—"}</p>
                      <p className="truncate font-nunito text-detail text-muted-foreground">{u.email}</p>
                    </div>
                  </button>
                  <div className="flex flex-wrap items-center justify-end gap-2">
                    {(u.is_owner || u.is_bootstrap) && (
                      <span
                        data-testid={`admin-owner-badge-${u.user_id}`}
                        className={`rounded-full border-2 px-2.5 py-0.5 font-data text-fine ${ROLE_PILL}`}
                      >
                        <Gem className="mr-1 inline icon-sm align-[-1px]" />Owner
                      </span>
                    )}
                    {u.is_admin && !u.is_owner && <Badge tone="primary">Admin</Badge>}
                    {u.has_gemini_key && (
                      <span
                        data-testid={`admin-byok-badge-${u.user_id}`}
                        title="Using their own Gemini API key — exempt from the monthly scan limit"
                        className="rounded-full border-2 px-2.5 py-0.5 font-data text-fine border-success/50 bg-success/10 text-success"
                      >
                        <KeyRound className="mr-1 inline icon-sm align-[-1px]" />BYOK
                      </span>
                    )}
                    {u.is_locked && (
                      <span
                        data-testid={`admin-locked-badge-${u.user_id}`}
                        className="rounded-full border-2 border-destructive/50 bg-destructive/10 px-2.5 py-0.5 font-data text-fine text-destructive"
                      >
                        <Lock className="mr-1 inline icon-sm align-[-1px]" />Locked
                      </span>
                    )}
                    {u.is_supporter && (
                      <span className="flex items-center gap-1.5">
                        <span
                          data-testid={`admin-supporter-badge-${u.user_id}`}
                          className={`rounded-full border-2 px-2.5 py-0.5 font-data text-fine ${SUPPORTER_PILL}`}
                        >
                          <Heart className="mr-1 inline icon-sm align-[-1px]" />Supporter
                        </span>
                      </span>
                    )}
                    {!u.is_bootstrap && (u.is_admin ? (
                      <button
                        data-testid={`admin-revoke-${u.user_id}`}
                        onClick={() => setRole(u.email, false)}
                        disabled={busyEmail === u.email}
                        className="btn-danger-cozy btn-sm disabled:opacity-50"
                      >
                        {busyEmail === u.email ? <Loader2 className="icon-sm animate-spin" /> : <Trash2 className="icon-sm" />}
                        Revoke admin
                      </button>
                    ) : (
                      <button
                        data-testid={`admin-grant-${u.user_id}`}
                        onClick={() => setRole(u.email, true)}
                        disabled={busyEmail === u.email}
                        className="btn-primary-cozy btn-sm disabled:opacity-50"
                      >
                        {busyEmail === u.email ? <Loader2 className="icon-sm animate-spin" /> : <ShieldCheck className="icon-sm" />}
                        Make admin
                      </button>
                    ))}
                    {!u.is_bootstrap && !u.is_owner && (
                      <button
                        data-testid={`admin-lock-${u.user_id}`}
                        onClick={() => setLock(u, !u.is_locked)}
                        disabled={busyEmail === u.email}
                        className={`${u.is_locked ? "btn-primary-cozy" : "btn-danger-cozy"} btn-sm disabled:opacity-50`}
                      >
                        {busyEmail === u.email ? (
                          <Loader2 className="icon-sm animate-spin" />
                        ) : u.is_locked ? (
                          <Unlock className="icon-sm" />
                        ) : (
                          <Lock className="icon-sm" />
                        )}
                        {u.is_locked ? "Unlock" : "Lock"}
                      </button>
                    )}
                    {!u.is_guest && (
                      <button
                        data-testid={`admin-supporter-toggle-${u.user_id}`}
                        onClick={() => setSupporter(u, !u.is_supporter)}
                        disabled={busyEmail === u.email}
                        className="btn-ghost-cozy btn-sm disabled:opacity-50"
                        title={u.is_supporter ? "Remove the Supporter badge" : "Give the Supporter thank-you badge"}
                      >
                        {busyEmail === u.email ? <Loader2 className="icon-sm animate-spin" /> : <Heart className="icon-sm" />}
                        {u.is_supporter ? "Remove Supporter" : "Make Supporter"}
                      </button>
                    )}
                    {!u.is_bootstrap && !u.is_owner && u.user_id !== user?.user_id && (
                      <button
                        data-testid={`admin-delete-user-${u.user_id}`}
                        onClick={() => deleteUser(u)}
                        disabled={busyEmail === u.email}
                        className="btn-danger-cozy btn-sm disabled:opacity-50"
                        title="Delete account and all content"
                      >
                        {busyEmail === u.email ? <Loader2 className="icon-sm animate-spin" /> : <UserX className="icon-sm" />}
                        Delete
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
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-muted text-muted-foreground">
                <Wrench className="icon-md" />
              </span>
              <SectionHeading as="h2" kicker="maintenance">Maintenance</SectionHeading>
            </div>
            <p className="mb-4 max-w-2xl font-nunito text-body text-muted-foreground">
              Clean up the database: removes all guest accounts and their data, plus orphaned
              records whose owning user or target content no longer exists. Real users and your
              owner account are never affected. Preview first to see exactly what will be removed.
            </p>
            <div className="flex flex-wrap gap-2">
              <button
                data-testid="admin-cleanup-preview"
                onClick={previewCleanup}
                disabled={cleanupBusy}
                className="btn-ghost-cozy btn-md disabled:opacity-50"
              >
                {cleanupBusy ? <Loader2 className="icon-md animate-spin" /> : <Eye className="icon-md" />}
                Preview cleanup
              </button>
              <button
                data-testid="admin-cleanup-run"
                onClick={runCleanup}
                disabled={cleanupBusy || !cleanupPreview || (!(cleanupPreview.account_count > 0) && Object.keys(cleanupPreview.deleted || {}).length === 0)}
                className="btn-danger-cozy btn-md disabled:opacity-50"
              >
                {cleanupBusy ? <Loader2 className="icon-md animate-spin" /> : <Trash2 className="icon-md" />}
                Clean up now
              </button>
            </div>
            {cleanupPreview && (
              <div data-testid="admin-cleanup-result" className="mt-4 rounded-xl border-2 border-dashed border-border bg-muted/40 p-3">
                <p className="mb-1 font-fredoka text-body font-semibold text-foreground">
                  {cleanupPreview.dry_run ? "Preview — would remove" : "Done — removed"}: {cleanupPreview.account_count} guest account(s)
                </p>
                {cleanupPreview.accounts?.length > 0 && (
                  <ul className="mb-2 max-h-32 overflow-y-auto font-data text-detail text-muted-foreground">
                    {cleanupPreview.accounts.map((e) => <li key={e}>{e}</li>)}
                  </ul>
                )}
                {Object.keys(cleanupPreview.deleted || {}).length > 0 && (
                  <ul className="mb-2 grid grid-cols-2 gap-x-4 font-data text-detail text-muted-foreground sm:grid-cols-3">
                    {Object.entries(cleanupPreview.deleted).map(([k, v]) => (
                      <li key={k}>{k}: <strong>{v}</strong></li>
                    ))}
                  </ul>
                )}
                <p className="font-nunito text-detail text-muted-foreground">
                  Remaining users after {cleanupPreview.dry_run ? "cleanup" : "this run"}: <strong>{cleanupPreview.remaining_users}</strong>
                  {cleanupPreview.dry_run && (cleanupPreview.account_count > 0 || Object.keys(cleanupPreview.deleted || {}).length > 0) && " — click “Clean up now” to confirm."}
                </p>
              </div>
            )}
          </div>
        </div>
  );
}
