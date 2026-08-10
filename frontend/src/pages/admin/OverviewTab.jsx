import { useEffect, useState } from "react";
import {
  Users, UserPlus, Inbox, Flag, ShieldAlert, Package, Rocket, Server,
  AlertTriangle, Info, CheckCircle2, ArrowRight, Loader2,
} from "lucide-react";
import api from "@/lib/api";
import { StatCard } from "./shared";

const TONE_BOX = {
  destructive: "border-destructive/50 bg-destructive/5",
  warning: "border-amber-500/40 bg-amber-500/5",
  muted: "border-border bg-card",
};
const TONE_ICON = {
  destructive: { Icon: AlertTriangle, cls: "text-destructive" },
  warning: { Icon: AlertTriangle, cls: "text-amber-600 dark:text-amber-400" },
  muted: { Icon: Info, cls: "text-muted-foreground" },
};

export default function OverviewTab({ onNavigate = () => {} }) {
  const [data, setData] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    (async () => {
      const specs = [
        ["counts", api.get("/admin/counts")],
        ["userStats", api.get("/admin/user-stats")],
        ["health", api.get("/admin/system-health")],
        ["security", api.get("/admin/security-events?limit=1")],
        ["blockedIps", api.get("/admin/security/blocked-ips")],
        ["deps", api.get("/admin/dependencies")],
        ["launch", api.get("/admin/launch-checklist")],
      ];
      const results = await Promise.allSettled(specs.map(([, p]) => p));
      if (!alive) return;
      const next = {};
      specs.forEach(([key], i) => { next[key] = results[i].status === "fulfilled" ? results[i].value.data : null; });
      setData(next);
      setLoading(false);
    })();
    return () => { alive = false; };
  }, []);

  if (loading) return <div className="flex h-40 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>;

  const { counts, userStats, health, security, blockedIps: blockedIpsResp, deps, launch } = data;
  const blockedIps = blockedIpsResp?.blocked || [];

  const inboxUnread = counts ? counts.dmca + counts.contact + counts.bug : null;
  const openReports = counts ? counts.reports : null;
  const totalVulns = deps ? deps.summary.python.vulnerable + deps.summary.node.vulnerable : null;
  const launchRemaining = launch ? launch.total - launch.done : null;
  const launchPct = launch && launch.total ? Math.round((launch.done / launch.total) * 100) : null;
  const lockouts = security?.summary?.login_lockout || 0;

  const criticalEvents = health ? health.ops_events.filter((e) => e.severity === "critical") : [];
  const dbDown = health ? health.db.ping_ms == null : false;
  const redisDown = health ? health.redis.configured && !health.redis.ok : false;
  const systemStatus = !health ? null : criticalEvents.length > 0 || dbDown ? "down" : redisDown || (health.email_outbox.failed || 0) > 0 ? "degraded" : "ok";
  const systemStatusLabel = { down: "Down", degraded: "Degraded", ok: "Operational" }[systemStatus] || "—";

  const alerts = [];
  if (criticalEvents.length > 0) {
    alerts.push({ id: "critical", tone: "destructive", tab: "system", text: `${criticalEvents.length} critical operational alert${criticalEvents.length > 1 ? "s" : ""} — ${criticalEvents[0].subject}` });
  }
  if (dbDown) alerts.push({ id: "db", tone: "destructive", tab: "system", text: "Database is unreachable" });
  if (redisDown) alerts.push({ id: "redis", tone: "warning", tab: "system", text: "Redis is configured but not responding — falling back to in-memory" });
  if (health && (health.email_outbox.failed || 0) > 0) {
    alerts.push({ id: "outbox", tone: "warning", tab: "system", text: `${health.email_outbox.failed} email${health.email_outbox.failed > 1 ? "s" : ""} failed to send` });
  }
  if (totalVulns > 0) alerts.push({ id: "vulns", tone: "destructive", tab: "deps", text: `${totalVulns} dependenc${totalVulns > 1 ? "ies" : "y"} with a known security advisory` });
  if (blockedIps.length > 0) alerts.push({ id: "blocked", tone: "warning", tab: "security", text: `${blockedIps.length} IP${blockedIps.length > 1 ? "s" : ""} currently blocked` });
  if (lockouts > 0) alerts.push({ id: "lockouts", tone: "warning", tab: "security", text: `${lockouts} account lockout${lockouts > 1 ? "s" : ""} recorded` });
  if (inboxUnread > 0) alerts.push({ id: "inbox", tone: "muted", tab: "inbox", text: `${inboxUnread} unread inbox item${inboxUnread > 1 ? "s" : ""}` });
  if (openReports > 0) alerts.push({ id: "reports", tone: "muted", tab: "reports", text: `${openReports} open content report${openReports > 1 ? "s" : ""}` });
  if (launchRemaining > 0) alerts.push({ id: "launch", tone: "muted", tab: "launch", text: `${launchRemaining} launch checklist item${launchRemaining > 1 ? "s" : ""} remaining` });

  return (
    <div data-testid="admin-overview-panel">
      <div data-testid="admin-overview-stats" className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        <StatCard testid="admin-overview-users" Icon={Users} label="Registered users" value={userStats?.total_users} trend={userStats?.trend?.registered} onClick={() => onNavigate("users")} />
        <StatCard testid="admin-overview-new" Icon={UserPlus} label="New · 30d" value={userStats?.new_30d} trend={userStats?.trend?.signups} onClick={() => onNavigate("users")} />
        <StatCard testid="admin-overview-inbox" Icon={Inbox} label="Inbox unread" value={inboxUnread} onClick={() => onNavigate("inbox")} />
        <StatCard testid="admin-overview-reports" Icon={Flag} label="Open reports" value={openReports} onClick={() => onNavigate("reports")} />
        <StatCard testid="admin-overview-security" Icon={ShieldAlert} label="Security alerts" value={lockouts + blockedIps.length} onClick={() => onNavigate("security")} />
        <StatCard testid="admin-overview-deps" Icon={Package} label="Dependency vulns" value={totalVulns} onClick={() => onNavigate("deps")} />
        <StatCard testid="admin-overview-launch" Icon={Rocket} label="Launch progress" value={launchPct != null ? `${launchPct}%` : undefined} onClick={() => onNavigate("launch")} />
        <StatCard testid="admin-overview-system" Icon={Server} label="System status" value={systemStatusLabel} onClick={() => onNavigate("system")} />
      </div>

      <h2 className="mb-3 font-fredoka text-lg font-bold text-foreground">Needs attention</h2>
      <div data-testid="admin-overview-alerts" className="flex flex-col gap-2">
        {alerts.length === 0 ? (
          <div data-testid="admin-overview-all-quiet" className="flex items-center gap-2 rounded-xl border-2 border-dashed border-border bg-muted/30 p-4 font-nunito text-sm text-muted-foreground">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" /> All quiet — nothing needs your attention right now.
          </div>
        ) : (
          alerts.map((a) => {
            const { Icon: AlertIcon, cls } = TONE_ICON[a.tone];
            return (
              <div key={a.id} data-testid={`admin-overview-alert-${a.id}`} className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 p-3 ${TONE_BOX[a.tone]}`}>
                <div className="flex items-center gap-2">
                  <AlertIcon className={`h-4 w-4 shrink-0 ${cls}`} />
                  <span className="font-nunito text-sm text-foreground">{a.text}</span>
                </div>
                <button
                  data-testid={`admin-overview-alert-review-${a.id}`}
                  onClick={() => onNavigate(a.tab)}
                  className="flex shrink-0 items-center gap-1 rounded-lg border-2 border-border bg-card px-2.5 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted"
                >
                  Review <ArrowRight className="h-3 w-3" />
                </button>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
