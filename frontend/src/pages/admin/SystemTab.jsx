import { StatBox } from "@/components/StatBox";
import { useState, useEffect, useCallback, useRef } from "react";
import { SectionHeading } from "@/components/SectionHeading";
import { toast } from "sonner";
import { Server, Database, Mail, Activity, AlertTriangle, RefreshCw, Loader2, Gauge, Boxes, CheckCircle2, CircleDashed, CircleDot, HardDrive } from "lucide-react";
import api from "@/lib/api";
import { Badge } from "./shared";
import KeyGenerator from "./KeyGenerator";
import { plural } from "@/lib/utils";
import { AlertBanner, UsageWarnings, UsageRows } from "./UsageLimits";

const CAT_DOT = ["bg-primary", "bg-sky-500", "bg-success", "bg-warning", "bg-violet-500", "bg-destructive", "bg-success", "bg-warning"];

const INT_STATUS = {
  ok:             { label: "Operational", tone: "text-success", dot: "bg-success", Icon: CheckCircle2 },
  configured:     { label: "Configured",  tone: "text-muted-foreground",     dot: "bg-muted-foreground",     Icon: CircleDot },
  degraded:       { label: "Degraded",    tone: "text-warning",   dot: "bg-warning",   Icon: AlertTriangle },
  not_configured: { label: "Not set",     tone: "text-muted-foreground", dot: "bg-muted-foreground/50", Icon: CircleDashed },
  down:           { label: "Down",        tone: "text-destructive", dot: "bg-destructive", Icon: AlertTriangle },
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
              <Loader2 className="icon-md animate-spin text-muted-foreground" />
            </div>
          ) : (
            <>
              {health.ops_events.some((e) => e.severity === "critical" && !e.resolved) && (
                <AlertBanner
                  testid="admin-ops-critical-banner"
                  title="Critical operational alert active"
                  lines={[`${health.ops_events.find((e) => e.severity === "critical" && !e.resolved)?.subject}. A control may be silently degraded — review the events below.`]}
                />
              )}
              <UsageWarnings usage={usage} />
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <StatBox size="sm" testid="admin-health-redis" icon={Server} label="Redis" value={health.redis.ok ? "Connected" : health.redis.configured ? "Down" : "Not set"} sub={<>{health.redis.ok ? `${health.redis.latency_ms} ms` : "in-memory fallback"}</>} />
                <StatBox size="sm" testid="admin-health-db" icon={Database} label="Database" value={<>{health.db.ping_ms != null ? `${health.db.ping_ms} ms` : "—"}</>} sub={<>pool {health.db.max_pool_size ?? "—"}{health.db.connections ? ` · ${health.db.connections.current} conns` : ""}</>} />
                <StatBox size="sm" testid="admin-health-outbox" icon={Mail} label="Email queue" value={<>{(health.email_outbox.queued || 0) + (health.email_outbox.sending || 0)} pending</>} sub={<>{health.email_outbox.failed || 0} failed · {health.email_outbox.sent || 0} sent</>} />
                <StatBox size="sm" testid="admin-health-render" icon={Activity} label="Share cache" value={health.render_cache_count} sub={<>cached images</>} />
              </div>

              {storage && (
                <div data-testid="admin-storage-card" className="rounded-xl border-2 border-border bg-card p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <SectionHeading as="h2" kicker="ops-events" Icon={HardDrive} iconClass="text-muted-foreground">Storage and usage</SectionHeading>
                    {storage.total_bytes ? (
                      <span className="font-nunito text-body text-muted-foreground">
                        <span data-testid="storage-used" className="font-bold text-foreground">{fmtBytes(storage.used_bytes)}</span>
                        {" of "}{fmtBytes(storage.total_bytes)} used
                        <span className={`ml-2 font-data text-fine ${storage.percent >= 90 ? "text-destructive" : storage.percent >= 75 ? "text-warning" : "text-success"}`}>{storage.percent}%</span>
                      </span>
                    ) : (
                      <span className="font-nunito text-detail text-muted-foreground">No capacity reference — set <span className="font-data">DB_QUOTA_MB</span></span>
                    )}
                  </div>

                  {storage.total_bytes && (
                    <>
                      <div data-testid="storage-bar" className="flex h-4 w-full overflow-hidden rounded-full bg-muted">
                        <div className="h-full bg-muted" title={`Database ${fmtBytes(storage.database_bytes)}`}
                             style={{ width: `${Math.max(0.5, (storage.database_bytes / storage.total_bytes) * 100)}%` }} />
                        {storage.other_bytes > 0 && (
                          <div className="h-full bg-warning/70" title={`Other files ${fmtBytes(storage.other_bytes)}`}
                               style={{ width: `${(storage.other_bytes / storage.total_bytes) * 100}%` }} />
                        )}
                      </div>
                      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 font-nunito text-detail text-muted-foreground">
                        <span className="flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-muted" /> Database {fmtBytes(storage.database_bytes)}</span>
                        {storage.source === "disk" && <span className="flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-warning/70" /> Other files {fmtBytes(storage.other_bytes)}</span>}
                        <span className="flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-muted-foreground/30" /> Free {fmtBytes(storage.free_bytes)}</span>
                      </div>
                    </>
                  )}

                  <div className="mt-4 border-t-2 border-border pt-3">
                    <p className="mb-2 font-fredoka text-body font-semibold text-foreground">Database breakdown <span className="font-nunito text-detail text-muted-foreground">({fmtBytes(storage.database_bytes)})</span></p>
                    <div data-testid="storage-categories" className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                      {storage.categories.map((c, i) => (
                        <div key={c.name} data-testid={`storage-cat-${c.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`} className="flex items-center justify-between gap-2 rounded-lg border-2 border-border bg-background/40 px-3 py-1.5">
                          <span className="flex items-center gap-2 font-nunito text-body text-foreground">
                            <span className={`inline-block h-2.5 w-2.5 rounded-full ${CAT_DOT[i % CAT_DOT.length]}`} />
                            {c.name}
                          </span>
                          <span className="font-data text-detail text-muted-foreground">{fmtBytes(c.bytes)} · {plural(c.count, "doc")}</span>
                        </div>
                      ))}
                    </div>
                    {storage.source === "disk" && (
                      <p className="mt-2 font-nunito text-fine text-muted-foreground">
                        "Other files" is everything else on the DB volume (OS, packages, logs). Uploaded images live in object storage, counted separately.
                      </p>
                    )}
                  </div>

                  {storage.object_storage?.ok && (
                    <div data-testid="storage-objstore" className="mt-4 border-t-2 border-border pt-3">
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                        <p className="flex items-center gap-2 font-fredoka text-body font-semibold text-foreground">
                          <Boxes className="icon-md text-muted-foreground" /> Object storage <span className="font-nunito text-detail text-muted-foreground">({plural(storage.object_storage.count, "file")})</span>
                        </p>
                        <span className="font-nunito text-body">
                          <span data-testid="objstore-used" className="font-bold text-foreground">{fmtBytes(storage.object_storage.total_bytes)}</span>
                          {storage.object_storage.total_capacity ? <span className="text-muted-foreground"> of {fmtBytes(storage.object_storage.total_capacity)}</span> : <span className="text-muted-foreground"> used</span>}
                          {storage.object_storage.percent != null && (
                            <span className={`ml-2 font-data text-fine ${storage.object_storage.percent >= 90 ? "text-destructive" : storage.object_storage.percent >= 75 ? "text-warning" : "text-success"}`}>{storage.object_storage.percent}%</span>
                          )}
                        </span>
                      </div>
                      {storage.object_storage.total_capacity ? (
                        <div className="mb-2 h-3 w-full overflow-hidden rounded-full bg-muted">
                          <div className={`h-full ${storage.object_storage.percent >= 90 ? "bg-destructive" : storage.object_storage.percent >= 75 ? "bg-warning" : "bg-success"}`}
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
                            <span className="flex items-center gap-2 font-nunito text-body text-foreground">
                              <span className={`inline-block h-2.5 w-2.5 rounded-full ${CAT_DOT[i % CAT_DOT.length]}`} />
                              {c.name}
                            </span>
                            <span className="font-data text-detail text-muted-foreground">{fmtBytes(c.bytes)} · {plural(c.count, "file")}</span>
                          </div>
                        ))}
                      </div>
                      {!storage.object_storage.total_capacity && (
                        <p className="mt-2 font-nunito text-fine text-muted-foreground">
                          Set <span className="font-data">OBJSTORE_QUOTA_MB</span> to show remaining capacity.{storage.object_storage.truncated ? " (Listing was truncated — total is a partial sum.)" : ""}
                        </p>
                      )}
                    </div>
                  )}
                  <UsageRows usage={usage} />
                </div>
              )}

              <div data-testid="admin-integrations" className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <SectionHeading as="h2" kicker="ops-events" Icon={Boxes} iconClass="text-muted-foreground">Integrations health</SectionHeading>
                  <div className="flex items-center gap-3">
                    {integrations?.checked_at && (
                      <span className="font-nunito text-detail text-muted-foreground">
                        checked {new Date(integrations.checked_at).toLocaleTimeString()}
                      </span>
                    )}
                    <button
                      data-testid="admin-integrations-refresh"
                      onClick={loadIntegrations}
                      disabled={intLoading}
                      className="btn-ghost-cozy btn-sm disabled:opacity-60"
                    >
                      {intLoading ? <Loader2 className="icon-sm animate-spin" /> : <RefreshCw className="icon-sm" />} Re-check
                    </button>
                  </div>
                </div>
                {!integrations ? (
                  <div className="flex h-24 items-center justify-center rounded-xl border-2 border-border bg-card">
                    <Loader2 className="icon-md animate-spin text-muted-foreground" />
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
                            <span className="truncate font-fredoka text-body font-semibold text-foreground">{it.name}</span>
                            <span className={`inline-block h-2.5 w-2.5 shrink-0 rounded-full ${s.dot}`} title={s.label} />
                          </div>
                          <div className={`flex items-center gap-1.5 ${s.tone}`}>
                            <StatusIcon className="icon-md" />
                            <span className="font-data text-fine">{s.label}</span>
                            {it.latency_ms != null && it.status !== "not_configured" && (
                              <span className="ml-auto font-data text-fine text-muted-foreground">{it.latency_ms} ms</span>
                            )}
                          </div>
                          <p className="font-nunito text-detail leading-snug text-muted-foreground">{it.detail}</p>
                          <span className="mt-0.5 font-data text-fine text-muted-foreground/70">{it.category}</span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between">
                <SectionHeading as="h2" kicker="ops-events">Recent operational events</SectionHeading>
                <button data-testid="admin-system-refresh" onClick={() => { loadSystemHealth(); loadOutbox(filterRef.current); loadScanUsage(); loadStorage(); }} className="btn-ghost-cozy btn-sm"><RefreshCw className="icon-sm" /> Refresh</button>
              </div>
              <div data-testid="admin-ops-events" className="flex flex-col gap-2">
                {health.ops_events.length === 0 ? (
                  <p className="font-nunito text-body text-muted-foreground">No operational alerts recorded — all quiet.</p>
                ) : health.ops_events.map((e, i) => (
                  <div key={i} data-testid={`admin-ops-event-${i}`} className={`rounded-xl border-2 p-3 ${e.severity === "critical" ? "border-destructive/50 bg-destructive/5" : e.severity === "warning" ? "border-warning/40 bg-warning/5" : "border-border bg-card"}`}>
                    <div className="flex flex-wrap items-center gap-2">
                      <AlertTriangle className={`icon-md ${e.severity === "critical" ? "text-destructive" : "text-warning"}`} />
                      <span className="font-fredoka text-body font-semibold text-foreground">{e.subject}</span>
                      {e.severity === "critical" && <span className="rounded-full border-2 border-destructive/40 bg-destructive/10 px-2 py-0.5 font-data text-fine text-destructive">Critical</span>}
                      <span className="font-nunito text-detail text-muted-foreground">{e.created_at ? new Date(e.created_at).toLocaleString() : ""}</span>
                    </div>
                    {e.detail && <pre className="mt-1.5 overflow-x-auto whitespace-pre-wrap break-all font-data text-detail text-muted-foreground">{JSON.stringify(e.detail)}</pre>}
                  </div>
                ))}
              </div>

              <div data-testid="admin-scan-usage" className="space-y-3">
                <SectionHeading as="h2" kicker="scan-usage">Scan usage this month</SectionHeading>
                {!scanUsage ? (
                  <p className="font-nunito text-body text-muted-foreground">Loading scan usage…</p>
                ) : (
                  <>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <StatBox size="sm" testid="scan-usage-total" icon={Gauge} label="Scans" value={scanUsage.total_scans} sub={<>across {scanUsage.scanners} user{scanUsage.scanners === 1 ? "" : "s"}</>} />
                      <StatBox size="sm" testid="scan-usage-near" label="Near their limit" value={scanUsage.near_ceiling} sub={<>≥80% of their tier's cap</>} className="border-warning/40 bg-warning/5" />
                      <StatBox size="sm" testid="scan-usage-at" label="At their limit" value={scanUsage.at_ceiling} sub={<>hit their tier's cap</>} className={scanUsage.at_ceiling > 0 ? "border-destructive/50 bg-destructive/5" : ""} />
                    </div>
                    <div data-testid="scan-usage-top" className="flex flex-col gap-2">
                      {scanUsage.top.length === 0 ? (
                        <p className="font-nunito text-body text-muted-foreground">No scans recorded this month yet.</p>
                      ) : scanUsage.top.map((u, i) => {
                        const unlimited = u.limit == null;
                        const pct = unlimited ? 0 : Math.min(100, Math.round((u.count / u.limit) * 100));
                        const tone = unlimited ? "muted" : u.count >= u.limit ? "destructive" : u.count >= 0.8 * u.limit ? "primary" : "muted";
                        return (
                          <div key={u.user_id} data-testid={`scan-usage-row-${i}`} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-border bg-card p-3">
                            <div className="min-w-0">
                              <p className="truncate font-fredoka text-body font-semibold text-foreground">{u.name || u.email}</p>
                              <p className="truncate font-nunito text-detail text-muted-foreground">{u.email}</p>
                            </div>
                            <div className="flex items-center gap-3">
                              {!unlimited && (
                                <div className="h-2 w-24 overflow-hidden rounded-full bg-muted">
                                  <div className={`h-full ${u.count >= u.limit ? "bg-destructive" : u.count >= 0.8 * u.limit ? "bg-warning" : "bg-primary"}`} style={{ width: `${pct}%` }} />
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
                <SectionHeading as="h2" kicker="email-queue">Email queue</SectionHeading>
                <div className="flex flex-wrap items-center gap-2">
                  {["", "queued", "failed", "sent", "sending", "expired"].map((s) => (
                    <button key={s || "all"} data-testid={`admin-outbox-filter-${s || "all"}`} onClick={() => setFilter(s)} className={`pill-cozy${outboxFilter === s ? " is-on" : ""}`}>{s ? `${s} (${outbox.counts[s] ?? 0})` : "all"}</button>
                  ))}
                  {(outbox.counts.failed || 0) > 0 && (
                    <button data-testid="admin-outbox-retry-all" disabled={busyRetry === "all"} onClick={() => retryOutbox({ all_failed: true }, "all")} className="btn-primary-cozy btn-sm disabled:opacity-60">{busyRetry === "all" ? <Loader2 className="icon-sm animate-spin" /> : <RefreshCw className="icon-sm" />} Retry all failed</button>
                  )}
                </div>
              </div>
              <div data-testid="admin-outbox-list" className="flex flex-col gap-2">
                {outbox.items.length === 0 ? (
                  <p className="font-nunito text-body text-muted-foreground">No emails in this view.</p>
                ) : outbox.items.map((m) => (
                  <div key={m.id} data-testid={`admin-outbox-item-${m.id}`} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-border bg-card p-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={m.status === "sent" ? "secondary" : m.status === "failed" ? "destructive" : "primary"}>{m.status}</Badge>
                        <span className="truncate font-fredoka text-body font-semibold text-foreground">{m.subject}</span>
                      </div>
                      <p className="mt-0.5 truncate font-nunito text-detail text-muted-foreground">{m.to} · {m.attempts} attempt{m.attempts === 1 ? "" : "s"} · {m.created_at ? new Date(m.created_at).toLocaleString() : ""}</p>
                    </div>
                    {(m.status === "failed" || m.status === "queued") && (
                      <button data-testid={`admin-outbox-retry-${m.id}`} disabled={busyRetry === m.id} onClick={() => retryOutbox({ id: m.id }, m.id)} className="btn-ghost-cozy btn-sm shrink-0 disabled:opacity-60">{busyRetry === m.id ? <Loader2 className="icon-sm animate-spin" /> : <RefreshCw className="icon-sm" />} Retry now</button>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
  );
}
