import { useState, useEffect, useCallback, useRef } from "react";
import { toast } from "sonner";
import { Server, Database, Mail, Activity, AlertTriangle, RefreshCw, Loader2, ShieldAlert, Gauge, Boxes, CheckCircle2, XCircle, AlertCircle, CircleDashed, CircleDot, HardDrive } from "lucide-react";
import api from "@/lib/api";
import { Badge } from "./shared";
import KeyGenerator from "./KeyGenerator";
import { UsageWarnings, UsageLimitsCard } from "./UsageLimits";

const CAT_DOT = ["bg-primary", "bg-sky-500", "bg-emerald-500", "bg-amber-500", "bg-violet-500", "bg-rose-500", "bg-teal-500", "bg-orange-500"];

const INT_STATUS = {
  ok:             { label: "Operational", tone: "text-emerald-600", dot: "bg-emerald-500", Icon: CheckCircle2 },
  configured:     { label: "Configured",  tone: "text-sky-600",     dot: "bg-sky-500",     Icon: CircleDot },
  degraded:       { label: "Degraded",    tone: "text-amber-600",   dot: "bg-amber-500",   Icon: AlertCircle },
  not_configured: { label: "Not set",     tone: "text-muted-foreground", dot: "bg-muted-foreground/50", Icon: CircleDashed },
  down:           { label: "Down",        tone: "text-destructive", dot: "bg-destructive", Icon: XCircle },
};

function fmtBytes(n) {
  if (n == null) return "—";
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0, v = n;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return `${v >= 100 || i === 0 ? Math.round(v) : v.toFixed(1)} ${u[i]}`;
}

export default function SystemTab() {
  const [health, setHealth] = useState(null);
  const [outbox, setOutbox] = useState({ items: [], counts: {} });
  const [outboxFilter, setOutboxFilter] = useState("");
  const [busyRetry, setBusyRetry] = useState(null);
  const [scanUsage, setScanUsage] = useState(null);
  const [storage, setStorage] = useState(null);
  const [usage, setUsage] = useState(null);
  const [integrations, setIntegrations] = useState(null);
  const [intLoading, setIntLoading] = useState(false);
  const filterRef = useRef("");

  const loadSystemHealth = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/system-health");
      setHealth(data);
    } catch { /* keep last snapshot on a transient poll failure */ }
  }, []);

  const loadScanUsage = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/scan-usage");
      setScanUsage(data);
    } catch { /* non-critical panel */ }
  }, []);

  const loadStorage = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/storage");
      setStorage(data);
    } catch { /* non-critical panel */ }
    try {
      const { data } = await api.get("/admin/usage-limits");
      setUsage(data);
    } catch { /* non-critical panel */ }
  }, []);

  // Integrations health makes LIVE external calls, so it loads once on mount +
  // on manual re-check — deliberately NOT part of the 30s auto-poll.
  const loadIntegrations = useCallback(async () => {
    setIntLoading(true);
    try {
      const { data } = await api.get("/admin/integrations-health");
      setIntegrations(data);
    } catch {
      toast.error("Couldn't run the integrations health check.");
    } finally {
      setIntLoading(false);
    }
  }, []);

  const loadOutbox = useCallback(async (status = "") => {
    try {
      const { data } = await api.get(`/admin/email-outbox?status=${status}`);
      setOutbox({ items: data.items || [], counts: data.counts || {} });
    } catch {
      toast.error("Couldn't load the email queue.");
    }
  }, []);

  // Load on mount + auto-refresh every 30s so the backlog and ops alerts stay
  // live without clicking Refresh. Uses a ref so the poll always reads the
  // current outbox filter.
  useEffect(() => {
    loadSystemHealth();
    loadOutbox(filterRef.current);
    loadScanUsage();
    loadStorage();
    loadIntegrations();
    const id = setInterval(() => {
      loadSystemHealth();
      loadOutbox(filterRef.current);
      loadScanUsage();
      loadStorage();
    }, 30000);
    return () => clearInterval(id);
  }, [loadSystemHealth, loadOutbox, loadScanUsage, loadStorage, loadIntegrations]);

  const setFilter = (s) => { setOutboxFilter(s); filterRef.current = s; loadOutbox(s); };

  const retryOutbox = async (payload, key) => {
    setBusyRetry(key);
    try {
      const { data } = await api.post("/admin/email-outbox/retry", payload);
      toast.success(`Requeued ${data.requeued} email${data.requeued === 1 ? "" : "s"}.`);
      loadOutbox(outboxFilter);
      loadSystemHealth();
    } catch {
      toast.error("Couldn't requeue. Please try again.");
    } finally { setBusyRetry(null); }
  };

  return (
        <div data-testid="admin-system-panel" className="space-y-6">
          <KeyGenerator />
          {!health ? (
            <div className="flex h-40 items-center justify-center">
              <Loader2 className="h-6 w-6 animate-spin text-primary" />
            </div>
          ) : (
            <>
              {health.ops_events.some((e) => e.severity === "critical") && (
                <div data-testid="admin-ops-critical-banner" className="flex items-start gap-3 rounded-xl border-2 border-destructive/50 bg-destructive/10 p-4">
                  <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-destructive" />
                  <div>
                    <p className="font-fredoka text-sm font-bold text-destructive">Critical operational alert active</p>
                    <p className="font-nunito text-xs text-muted-foreground">
                      {health.ops_events.filter((e) => e.severity === "critical")[0]?.subject}. A control may be silently degraded — review the events below.
                    </p>
                  </div>
                </div>
              )}
              <UsageWarnings warnings={usage?.warnings} />
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <div data-testid="admin-health-redis" className="rounded-xl border-2 border-border bg-card p-4">
                  <div className="mb-1 flex items-center gap-2 text-muted-foreground"><Server className="h-4 w-4" /><span className="font-fredoka text-sm font-semibold">Redis</span></div>
                  <p className="font-fredoka text-lg font-bold text-foreground">{health.redis.ok ? "Connected" : health.redis.configured ? "Down" : "Not set"}</p>
                  <p className="font-nunito text-xs text-muted-foreground">{health.redis.ok ? `${health.redis.latency_ms} ms` : "in-memory fallback"}</p>
                </div>
                <div data-testid="admin-health-db" className="rounded-xl border-2 border-border bg-card p-4">
                  <div className="mb-1 flex items-center gap-2 text-muted-foreground"><Database className="h-4 w-4" /><span className="font-fredoka text-sm font-semibold">Database</span></div>
                  <p className="font-fredoka text-lg font-bold text-foreground">{health.db.ping_ms != null ? `${health.db.ping_ms} ms` : "—"}</p>
                  <p className="font-nunito text-xs text-muted-foreground">pool {health.db.max_pool_size ?? "—"}{health.db.connections ? ` · ${health.db.connections.current} conns` : ""}</p>
                </div>
                <div data-testid="admin-health-outbox" className="rounded-xl border-2 border-border bg-card p-4">
                  <div className="mb-1 flex items-center gap-2 text-muted-foreground"><Mail className="h-4 w-4" /><span className="font-fredoka text-sm font-semibold">Email queue</span></div>
                  <p className="font-fredoka text-lg font-bold text-foreground">{(health.email_outbox.queued || 0) + (health.email_outbox.sending || 0)} pending</p>
                  <p className="font-nunito text-xs text-muted-foreground">{health.email_outbox.failed || 0} failed · {health.email_outbox.sent || 0} sent</p>
                </div>
                <div data-testid="admin-health-render" className="rounded-xl border-2 border-border bg-card p-4">
                  <div className="mb-1 flex items-center gap-2 text-muted-foreground"><Activity className="h-4 w-4" /><span className="font-fredoka text-sm font-semibold">Share cache</span></div>
                  <p className="font-fredoka text-lg font-bold text-foreground">{health.render_cache_count}</p>
                  <p className="font-nunito text-xs text-muted-foreground">cached images</p>
                </div>
              </div>

              {storage && (
                <div data-testid="admin-storage-card" className="rounded-xl border-2 border-border bg-card p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h2 className="flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
                      <HardDrive className="h-5 w-5 text-primary" /> Storage
                    </h2>
                    {storage.total_bytes ? (
                      <span className="font-nunito text-sm text-muted-foreground">
                        <span data-testid="storage-used" className="font-bold text-foreground">{fmtBytes(storage.used_bytes)}</span>
                        {" of "}{fmtBytes(storage.total_bytes)} used
                        <span className={`ml-2 font-vt323 text-[11px] uppercase tracking-wider ${storage.percent >= 90 ? "text-destructive" : storage.percent >= 75 ? "text-amber-600" : "text-emerald-600"}`}>{storage.percent}%</span>
                      </span>
                    ) : (
                      <span className="font-nunito text-xs text-muted-foreground">No capacity reference — set <span className="font-mono">DB_QUOTA_MB</span></span>
                    )}
                  </div>

                  {storage.total_bytes && (
                    <>
                      <div data-testid="storage-bar" className="flex h-4 w-full overflow-hidden rounded-full bg-muted">
                        <div className="h-full bg-primary" title={`Database ${fmtBytes(storage.database_bytes)}`}
                             style={{ width: `${Math.max(0.5, (storage.database_bytes / storage.total_bytes) * 100)}%` }} />
                        {storage.other_bytes > 0 && (
                          <div className="h-full bg-amber-400" title={`Other files ${fmtBytes(storage.other_bytes)}`}
                               style={{ width: `${(storage.other_bytes / storage.total_bytes) * 100}%` }} />
                        )}
                      </div>
                      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-nunito text-xs text-muted-foreground">
                        <span className="flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-primary" /> Database {fmtBytes(storage.database_bytes)}</span>
                        {storage.source === "disk" && <span className="flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-amber-400" /> Other files {fmtBytes(storage.other_bytes)}</span>}
                        <span className="flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-muted-foreground/30" /> Free {fmtBytes(storage.free_bytes)}</span>
                      </div>
                    </>
                  )}

                  <div className="mt-4 border-t-2 border-border pt-3">
                    <p className="mb-2 font-fredoka text-sm font-semibold text-foreground">Database breakdown <span className="font-nunito text-xs text-muted-foreground">({fmtBytes(storage.database_bytes)})</span></p>
                    <div data-testid="storage-categories" className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                      {storage.categories.map((c, i) => (
                        <div key={c.name} data-testid={`storage-cat-${c.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`} className="flex items-center justify-between gap-2 rounded-lg border-2 border-border bg-background/40 px-3 py-1.5">
                          <span className="flex items-center gap-2 font-nunito text-sm text-foreground">
                            <span className={`inline-block h-2.5 w-2.5 rounded-full ${CAT_DOT[i % CAT_DOT.length]}`} />
                            {c.name}
                          </span>
                          <span className="font-mono text-xs text-muted-foreground">{fmtBytes(c.bytes)} · {c.count.toLocaleString()} docs</span>
                        </div>
                      ))}
                    </div>
                    {storage.source === "disk" && (
                      <p className="mt-2 font-nunito text-[11px] text-muted-foreground">
                        "Other files" is everything else on the DB volume (OS, packages, logs). Uploaded images live in object storage, counted separately.
                      </p>
                    )}
                  </div>

                  {storage.object_storage?.ok && (
                    <div data-testid="storage-objstore" className="mt-4 border-t-2 border-border pt-3">
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                        <p className="flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground">
                          <Boxes className="h-4 w-4 text-primary" /> Object storage <span className="font-nunito text-xs text-muted-foreground">(images · {storage.object_storage.count.toLocaleString()} files)</span>
                        </p>
                        <span className="font-nunito text-sm">
                          <span data-testid="objstore-used" className="font-bold text-foreground">{fmtBytes(storage.object_storage.total_bytes)}</span>
                          {storage.object_storage.total_capacity ? <span className="text-muted-foreground"> of {fmtBytes(storage.object_storage.total_capacity)}</span> : <span className="text-muted-foreground"> used</span>}
                          {storage.object_storage.percent != null && (
                            <span className={`ml-2 font-vt323 text-[11px] uppercase tracking-wider ${storage.object_storage.percent >= 90 ? "text-destructive" : storage.object_storage.percent >= 75 ? "text-amber-600" : "text-emerald-600"}`}>{storage.object_storage.percent}%</span>
                          )}
                        </span>
                      </div>
                      {storage.object_storage.total_capacity ? (
                        <div className="mb-2 h-3 w-full overflow-hidden rounded-full bg-muted">
                          <div className={`h-full ${storage.object_storage.percent >= 90 ? "bg-destructive" : storage.object_storage.percent >= 75 ? "bg-amber-500" : "bg-emerald-500"}`}
                               style={{ width: `${Math.min(100, storage.object_storage.percent || 0)}%` }} />
                        </div>
                      ) : (
                        <div className="mb-2 flex h-3 w-full overflow-hidden rounded-full bg-muted">
                          {storage.object_storage.categories.map((c, i) => (
                            <div key={c.name} className={`h-full ${CAT_DOT[i % CAT_DOT.length]}`}
                                 title={`${c.name} ${fmtBytes(c.bytes)}`}
                                 style={{ width: `${storage.object_storage.total_bytes ? (c.bytes / storage.object_storage.total_bytes) * 100 : 0}%` }} />
                          ))}
                        </div>
                      )}
                      <div data-testid="objstore-categories" className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                        {storage.object_storage.categories.map((c, i) => (
                          <div key={c.name} data-testid={`objstore-cat-${c.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`} className="flex items-center justify-between gap-2 rounded-lg border-2 border-border bg-background/40 px-3 py-1.5">
                            <span className="flex items-center gap-2 font-nunito text-sm text-foreground">
                              <span className={`inline-block h-2.5 w-2.5 rounded-full ${CAT_DOT[i % CAT_DOT.length]}`} />
                              {c.name}
                            </span>
                            <span className="font-mono text-xs text-muted-foreground">{fmtBytes(c.bytes)} · {c.count.toLocaleString()} files</span>
                          </div>
                        ))}
                      </div>
                      {!storage.object_storage.total_capacity && (
                        <p className="mt-2 font-nunito text-[11px] text-muted-foreground">
                          Set <span className="font-mono">OBJSTORE_QUOTA_MB</span> to show remaining capacity.{storage.object_storage.truncated ? " (Listing was truncated — total is a partial sum.)" : ""}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              )}

              {usage && <UsageLimitsCard data={usage} />}

              <div data-testid="admin-integrations" className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h2 className="flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
                    <Boxes className="h-5 w-5 text-primary" /> Integrations health
                  </h2>
                  <div className="flex items-center gap-3">
                    {integrations?.checked_at && (
                      <span className="font-nunito text-xs text-muted-foreground">
                        checked {new Date(integrations.checked_at).toLocaleTimeString()}
                      </span>
                    )}
                    <button
                      data-testid="admin-integrations-refresh"
                      onClick={loadIntegrations}
                      disabled={intLoading}
                      className="btn-ghost-cozy flex items-center gap-1.5 px-3 py-1.5 text-xs disabled:opacity-60"
                    >
                      {intLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />} Re-check
                    </button>
                  </div>
                </div>
                {!integrations ? (
                  <div className="flex h-24 items-center justify-center rounded-xl border-2 border-border bg-card">
                    <Loader2 className="h-5 w-5 animate-spin text-primary" />
                  </div>
                ) : (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {integrations.integrations.map((it) => {
                      const s = INT_STATUS[it.status] || INT_STATUS.not_configured;
                      const StatusIcon = s.Icon;
                      return (
                        <div
                          key={it.name}
                          data-testid={`integration-${it.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}
                          className="flex flex-col gap-1.5 rounded-xl border-2 border-border bg-card p-4"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="truncate font-fredoka text-sm font-semibold text-foreground">{it.name}</span>
                            <span className={`inline-block h-2.5 w-2.5 shrink-0 rounded-full ${s.dot}`} title={s.label} />
                          </div>
                          <div className={`flex items-center gap-1.5 ${s.tone}`}>
                            <StatusIcon className="h-4 w-4" />
                            <span className="font-vt323 text-[11px] uppercase tracking-wider">{s.label}</span>
                            {it.latency_ms != null && it.status !== "not_configured" && (
                              <span className="ml-auto font-nunito text-[11px] text-muted-foreground">{it.latency_ms} ms</span>
                            )}
                          </div>
                          <p className="font-nunito text-xs leading-snug text-muted-foreground">{it.detail}</p>
                          <span className="mt-0.5 font-vt323 text-[10px] uppercase tracking-wider text-muted-foreground/70">{it.category}</span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between">
                <h2 className="font-fredoka text-lg font-bold text-foreground">Recent operational events</h2>
                <button data-testid="admin-system-refresh" onClick={() => { loadSystemHealth(); loadOutbox(filterRef.current); loadScanUsage(); loadStorage(); }} className="flex items-center gap-1.5 rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted"><RefreshCw className="h-3.5 w-3.5" /> Refresh</button>
              </div>
              <div data-testid="admin-ops-events" className="flex flex-col gap-2">
                {health.ops_events.length === 0 ? (
                  <p className="font-nunito text-sm text-muted-foreground">No operational alerts recorded — all quiet.</p>
                ) : health.ops_events.map((e, i) => (
                  <div key={i} data-testid={`admin-ops-event-${i}`} className={`rounded-xl border-2 p-3 ${e.severity === "critical" ? "border-destructive/50 bg-destructive/5" : e.severity === "warning" ? "border-amber-500/40 bg-amber-500/5" : "border-border bg-card"}`}>
                    <div className="flex flex-wrap items-center gap-2">
                      <AlertTriangle className={`h-4 w-4 ${e.severity === "critical" ? "text-destructive" : "text-amber-500"}`} />
                      <span className="font-fredoka text-sm font-semibold text-foreground">{e.subject}</span>
                      {e.severity === "critical" && <span className="rounded-full border-2 border-destructive/40 bg-destructive/10 px-2 py-0.5 font-vt323 text-[11px] uppercase tracking-wider text-destructive">critical</span>}
                      <span className="font-nunito text-xs text-muted-foreground">{e.created_at ? new Date(e.created_at).toLocaleString() : ""}</span>
                    </div>
                    {e.detail && <pre className="mt-1.5 overflow-x-auto whitespace-pre-wrap break-all font-mono text-xs text-muted-foreground">{JSON.stringify(e.detail)}</pre>}
                  </div>
                ))}
              </div>

              <div data-testid="admin-scan-usage" className="space-y-3">
                <h2 className="font-fredoka text-lg font-bold text-foreground">Scan usage this month</h2>
                {!scanUsage ? (
                  <p className="font-nunito text-sm text-muted-foreground">Loading scan usage…</p>
                ) : (
                  <>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <div data-testid="scan-usage-total" className="rounded-xl border-2 border-border bg-card p-4">
                        <div className="mb-1 flex items-center gap-2 text-muted-foreground"><Gauge className="h-4 w-4" /><span className="font-fredoka text-sm font-semibold">Scans</span></div>
                        <p className="font-fredoka text-lg font-bold text-foreground">{scanUsage.total_scans}</p>
                        <p className="font-nunito text-xs text-muted-foreground">across {scanUsage.scanners} user{scanUsage.scanners === 1 ? "" : "s"}</p>
                      </div>
                      <div data-testid="scan-usage-near" className="rounded-xl border-2 border-amber-500/40 bg-amber-500/5 p-4">
                        <div className="mb-1 flex items-center gap-2 text-amber-600"><span className="font-fredoka text-sm font-semibold">Near their limit</span></div>
                        <p className="font-fredoka text-lg font-bold text-foreground">{scanUsage.near_ceiling}</p>
                        <p className="font-nunito text-xs text-muted-foreground">≥80% of their tier's cap</p>
                      </div>
                      <div data-testid="scan-usage-at" className={`rounded-xl border-2 p-4 ${scanUsage.at_ceiling > 0 ? "border-destructive/50 bg-destructive/5" : "border-border bg-card"}`}>
                        <div className="mb-1 flex items-center gap-2 text-muted-foreground"><span className="font-fredoka text-sm font-semibold">At their limit</span></div>
                        <p className="font-fredoka text-lg font-bold text-foreground">{scanUsage.at_ceiling}</p>
                        <p className="font-nunito text-xs text-muted-foreground">hit their tier's cap</p>
                      </div>
                    </div>
                    <div data-testid="scan-usage-top" className="flex flex-col gap-2">
                      {scanUsage.top.length === 0 ? (
                        <p className="font-nunito text-sm text-muted-foreground">No scans recorded this month yet.</p>
                      ) : scanUsage.top.map((u, i) => {
                        const unlimited = u.limit == null;
                        const pct = unlimited ? 0 : Math.min(100, Math.round((u.count / u.limit) * 100));
                        const tone = unlimited ? "muted" : u.count >= u.limit ? "destructive" : u.count >= 0.8 * u.limit ? "primary" : "muted";
                        return (
                          <div key={u.user_id} data-testid={`scan-usage-row-${i}`} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-border bg-card p-3">
                            <div className="min-w-0">
                              <p className="truncate font-fredoka text-sm font-semibold text-foreground">{u.name || u.email}</p>
                              <p className="truncate font-nunito text-xs text-muted-foreground">{u.email}</p>
                            </div>
                            <div className="flex items-center gap-3">
                              {!unlimited && (
                                <div className="h-2 w-24 overflow-hidden rounded-full bg-muted">
                                  <div className={`h-full ${u.count >= u.limit ? "bg-destructive" : u.count >= 0.8 * u.limit ? "bg-amber-500" : "bg-primary"}`} style={{ width: `${pct}%` }} />
                                </div>
                              )}
                              <Badge tone={tone}>{unlimited ? `${u.count} / Unlimited` : `${u.count} / ${u.limit}`}</Badge>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-fredoka text-lg font-bold text-foreground">Email queue</h2>
                <div className="flex flex-wrap items-center gap-2">
                  {["", "queued", "failed", "sent", "sending", "expired"].map((s) => (
                    <button key={s || "all"} data-testid={`admin-outbox-filter-${s || "all"}`} onClick={() => setFilter(s)} className={`rounded-lg border-2 px-2.5 py-1 font-fredoka text-xs font-semibold transition-colors ${outboxFilter === s ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"}`}>{s ? `${s} (${outbox.counts[s] ?? 0})` : "all"}</button>
                  ))}
                  {(outbox.counts.failed || 0) > 0 && (
                    <button data-testid="admin-outbox-retry-all" disabled={busyRetry === "all"} onClick={() => retryOutbox({ all_failed: true }, "all")} className="flex items-center gap-1.5 rounded-lg border-2 border-primary bg-primary px-3 py-1 font-fredoka text-xs font-semibold text-primary-foreground transition-opacity disabled:opacity-60">{busyRetry === "all" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />} Retry all failed</button>
                  )}
                </div>
              </div>
              <div data-testid="admin-outbox-list" className="flex flex-col gap-2">
                {outbox.items.length === 0 ? (
                  <p className="font-nunito text-sm text-muted-foreground">No emails in this view.</p>
                ) : outbox.items.map((m) => (
                  <div key={m.id} data-testid={`admin-outbox-item-${m.id}`} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-border bg-card p-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={m.status === "sent" ? "secondary" : m.status === "failed" ? "destructive" : "primary"}>{m.status}</Badge>
                        <span className="truncate font-fredoka text-sm font-semibold text-foreground">{m.subject}</span>
                      </div>
                      <p className="mt-0.5 truncate font-nunito text-xs text-muted-foreground">{m.to} · {m.attempts} attempt{m.attempts === 1 ? "" : "s"} · {m.created_at ? new Date(m.created_at).toLocaleString() : ""}</p>
                    </div>
                    {(m.status === "failed" || m.status === "queued") && (
                      <button data-testid={`admin-outbox-retry-${m.id}`} disabled={busyRetry === m.id} onClick={() => retryOutbox({ id: m.id }, m.id)} className="flex shrink-0 items-center gap-1.5 rounded-lg border-2 border-border bg-card px-2.5 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted disabled:opacity-60">{busyRetry === m.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />} Retry now</button>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
  );
}
