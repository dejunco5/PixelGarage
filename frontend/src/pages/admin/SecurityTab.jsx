import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { ShieldCheck, ShieldAlert, Ban, Globe, Unlock, Loader2 } from "lucide-react";
import api from "@/lib/api";
import { useConfirm } from "@/context/ConfirmContext";
import { Switch } from "@/components/ui/switch";
import { Input } from "@/components/ui/input";
import { Badge, SECURITY_EVENTS } from "./shared";

export default function SecurityTab() {
  const confirm = useConfirm();
  const [securityEvents, setSecurityEvents] = useState([]);
  const [securitySummary, setSecuritySummary] = useState({});
  const [securityTopIps, setSecurityTopIps] = useState([]);
  const [blockedIps, setBlockedIps] = useState([]);
  const [securityFilter, setSecurityFilter] = useState("");
  const [busyIp, setBusyIp] = useState(null);
  const [autoBlock, setAutoBlock] = useState({ auto_block_enabled: false, auto_block_threshold: 10, auto_block_window_min: 15, auto_block_hours: 24 });
  const [savingAutoBlock, setSavingAutoBlock] = useState(false);
  const [loading, setLoading] = useState(false);

  const loadSecurityEvents = useCallback(async (evt) => {
    setLoading(true);
    try {
      const [ev, bl] = await Promise.all([
        api.get(`/admin/security-events?event=${encodeURIComponent(evt || "")}&limit=200`),
        api.get("/admin/security/blocked-ips"),
      ]);
      setSecurityEvents(ev.data.events || []);
      setSecuritySummary(ev.data.summary || {});
      setSecurityTopIps(ev.data.top_ips || []);
      setBlockedIps(bl.data.blocked || []);
      try {
        const { data: cfg } = await api.get("/admin/security/settings");
        setAutoBlock(cfg);
      } catch { /* non-blocking */ }
    } catch {
      toast.error("Couldn't load the security audit log.");
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { loadSecurityEvents(securityFilter); }, [securityFilter, loadSecurityEvents]);

  const blockIp = async (ip, confirmSelf = false) => {
    setBusyIp(ip);
    try {
      await api.post("/admin/security/block-ip", { ip, hours: 24, confirm_self_lockout: confirmSelf });
      toast.success(`Blocked ${ip} for 24 hours`);
      loadSecurityEvents(securityFilter);
    } catch (e) {
      const detail = e?.response?.data?.detail;
      if (e?.response?.status === 400 && detail?.code === "self_lockout") {
        const ok = await confirm({
          title: "Block your own IP?",
          description: "This is your current network — you'll be locked out of login from here for 24 hours. Continue?",
          confirmText: "Block anyway", destructive: true,
        });
        if (ok) return blockIp(ip, true);
      } else {
        toast.error("Couldn't block that IP. Please try again.");
      }
    } finally { setBusyIp(null); }
  };

  const unblockIp = async (ip) => {
    setBusyIp(ip);
    try {
      await api.post("/admin/security/unblock-ip", { ip });
      toast.success(`Unblocked ${ip}`);
      loadSecurityEvents(securityFilter);
    } catch {
      toast.error("Couldn't unblock that IP. Please try again.");
    } finally { setBusyIp(null); }
  };

  const saveAutoBlock = async (next) => {
    setSavingAutoBlock(true);
    try {
      const { data } = await api.post("/admin/security/settings", next);
      setAutoBlock(data);
      toast.success(data.auto_block_enabled ? "Auto-block is on" : "Auto-block settings saved");
    } catch {
      toast.error("Couldn't save auto-block settings.");
      loadSecurityEvents(securityFilter);
    } finally { setSavingAutoBlock(false); }
  };

  if (loading) return <div className="flex h-40 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>;
  return (
        <div data-testid="admin-security-panel">
          <div data-testid="admin-security-autoblock" className="mb-5 rounded-xl border-2 border-border bg-card p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-start gap-3">
                <ShieldCheck className="mt-0.5 h-5 w-5 text-primary" />
                <div>
                  <p className="font-fredoka text-sm font-bold text-foreground">Auto-block offenders</p>
                  <p className="max-w-md font-nunito text-xs text-muted-foreground">
                    Automatically block an IP once it crosses your failed-login threshold — no need to watch this panel.
                  </p>
                </div>
              </div>
              <Switch
                data-testid="admin-autoblock-toggle"
                checked={!!autoBlock.auto_block_enabled}
                disabled={savingAutoBlock}
                onCheckedChange={(v) => saveAutoBlock({ ...autoBlock, auto_block_enabled: v })}
              />
            </div>
            {autoBlock.auto_block_enabled && (
              <div className="mt-4 flex flex-wrap items-end gap-4 border-t-2 border-dashed border-border pt-4">
                <label className="flex flex-col gap-1">
                  <span className="font-vt323 text-xs uppercase tracking-wider text-muted-foreground">Failed logins</span>
                  <Input
                    data-testid="admin-autoblock-threshold"
                    type="number" min={2} max={1000}
                    className="w-24"
                    value={autoBlock.auto_block_threshold}
                    onChange={(e) => setAutoBlock({ ...autoBlock, auto_block_threshold: Number(e.target.value) })}
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-vt323 text-xs uppercase tracking-wider text-muted-foreground">Within (minutes)</span>
                  <Input
                    data-testid="admin-autoblock-window"
                    type="number" min={1} max={1440}
                    className="w-24"
                    value={autoBlock.auto_block_window_min}
                    onChange={(e) => setAutoBlock({ ...autoBlock, auto_block_window_min: Number(e.target.value) })}
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-vt323 text-xs uppercase tracking-wider text-muted-foreground">Block for (hours)</span>
                  <Input
                    data-testid="admin-autoblock-hours"
                    type="number" min={1} max={168}
                    className="w-24"
                    value={autoBlock.auto_block_hours}
                    onChange={(e) => setAutoBlock({ ...autoBlock, auto_block_hours: Number(e.target.value) })}
                  />
                </label>
                <button
                  data-testid="admin-autoblock-save"
                  disabled={savingAutoBlock}
                  onClick={() => saveAutoBlock(autoBlock)}
                  className="rounded-lg border-2 border-primary bg-primary px-4 py-2 font-fredoka text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50"
                >
                  Save
                </button>
              </div>
            )}
          </div>

          <div className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {Object.entries(SECURITY_EVENTS).map(([key, meta]) => {
              const Icon = meta.Icon;
              return (
                <div
                  key={key}
                  data-testid={`admin-security-stat-${key}`}
                  className="rounded-xl border-2 border-border bg-card p-4"
                >
                  <div className="mb-1 flex items-center gap-2 text-muted-foreground">
                    <Icon className="h-4 w-4" />
                    <span className="font-vt323 text-xs uppercase tracking-wider">{meta.label}</span>
                  </div>
                  <p className="font-fredoka text-2xl font-bold text-foreground">{securitySummary[key] || 0}</p>
                </div>
              );
            })}
          </div>

          <div className="mb-4 flex flex-wrap gap-2">
            {[{ id: "", label: "All events" }, ...Object.entries(SECURITY_EVENTS).map(([id, m]) => ({ id, label: m.label }))].map((f) => (
              <button
                key={f.id || "all"}
                data-testid={`admin-security-filter-${f.id || "all"}`}
                onClick={() => setSecurityFilter(f.id)}
                className={`rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors ${
                  securityFilter === f.id ? "border-primary bg-primary text-primary-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          {securityTopIps.length > 0 && (
            <div data-testid="admin-security-top-ips" className="mb-5 rounded-xl border-2 border-border bg-muted/30 p-4">
              <div className="mb-3 flex items-center gap-2 text-foreground">
                <Ban className="h-4 w-4 text-destructive" />
                <span className="font-fredoka text-sm font-bold">Top offending IPs</span>
                <span className="font-nunito text-xs text-muted-foreground">— repeated failed logins &amp; lockouts</span>
              </div>
              <div className="flex flex-col gap-2">
                {securityTopIps.map((r, i) => {
                  const isBlocked = blockedIps.some((b) => b.ip === r.ip);
                  return (
                    <div
                      key={r.ip}
                      data-testid={`admin-security-ip-${i}`}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border-2 border-border bg-card px-3 py-2"
                    >
                      <button
                        onClick={() => setSecurityFilter("login_failed")}
                        title="Filter to failed logins"
                        className="flex items-center gap-2 rounded transition-opacity hover:opacity-70"
                      >
                        <Globe className="h-3.5 w-3.5 text-muted-foreground" />
                        <span className="font-mono text-sm text-foreground">{r.ip}</span>
                        {r.targets > 1 && (
                          <span className="font-nunito text-xs text-muted-foreground">· {r.targets} accounts</span>
                        )}
                      </button>
                      <div className="flex items-center gap-2">
                        <span data-testid={`admin-security-ip-failed-${i}`} className="inline-flex items-center gap-1 rounded-full bg-destructive/10 px-2 py-0.5 font-fredoka text-xs font-bold text-destructive">
                          {r.failed} failed
                        </span>
                        {r.lockouts > 0 && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2 py-0.5 font-fredoka text-xs font-bold text-amber-600 dark:text-amber-400">
                            {r.lockouts} lockout{r.lockouts > 1 ? "s" : ""}
                          </span>
                        )}
                        {isBlocked ? (
                          <button
                            data-testid={`admin-security-unblock-${i}`}
                            disabled={busyIp === r.ip}
                            onClick={() => unblockIp(r.ip)}
                            className="inline-flex items-center gap-1 rounded-lg border-2 border-border bg-muted px-2.5 py-1 font-fredoka text-xs font-semibold text-foreground transition-colors hover:bg-card disabled:opacity-50"
                          >
                            <Unlock className="h-3 w-3" /> Unblock
                          </button>
                        ) : (
                          <button
                            data-testid={`admin-security-block-${i}`}
                            disabled={busyIp === r.ip}
                            onClick={() => blockIp(r.ip)}
                            className="inline-flex items-center gap-1 rounded-lg border-2 border-destructive bg-destructive/10 px-2.5 py-1 font-fredoka text-xs font-semibold text-destructive transition-colors hover:bg-destructive hover:text-white disabled:opacity-50"
                          >
                            <Ban className="h-3 w-3" /> Block 24h
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {blockedIps.length > 0 && (
            <div data-testid="admin-security-blocked-ips" className="mb-5 rounded-xl border-2 border-destructive/40 bg-destructive/5 p-4">
              <div className="mb-3 flex items-center gap-2 text-foreground">
                <ShieldAlert className="h-4 w-4 text-destructive" />
                <span className="font-fredoka text-sm font-bold">Currently blocked IPs</span>
                <span className="font-nunito text-xs text-muted-foreground">— login rejected until they expire</span>
              </div>
              <div className="flex flex-col gap-2">
                {blockedIps.map((b, i) => (
                  <div
                    key={b.ip}
                    data-testid={`admin-security-blocked-${i}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border-2 border-border bg-card px-3 py-2"
                  >
                    <div className="flex items-center gap-2">
                      <Ban className="h-3.5 w-3.5 text-destructive" />
                      <span className="font-mono text-sm text-foreground">{b.ip}</span>
                      <span className="font-nunito text-xs text-muted-foreground">
                        expires {b.expires_at ? new Date(b.expires_at).toLocaleString() : ""}
                      </span>
                    </div>
                    <button
                      data-testid={`admin-security-blocked-unblock-${i}`}
                      disabled={busyIp === b.ip}
                      onClick={() => unblockIp(b.ip)}
                      className="inline-flex items-center gap-1 rounded-lg border-2 border-border bg-muted px-2.5 py-1 font-fredoka text-xs font-semibold text-foreground transition-colors hover:bg-card disabled:opacity-50"
                    >
                      <Unlock className="h-3 w-3" /> Unblock
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <p className="mb-3 font-nunito text-xs text-muted-foreground">
            Rolling 90-day audit trail (auto-expires). Showing the {securityEvents.length} most recent
            {securityFilter ? ` ${SECURITY_EVENTS[securityFilter]?.label.toLowerCase()}` : ""} events.
          </p>

          <div data-testid="admin-security-list" className="flex flex-col gap-2">
            {securityEvents.length === 0 ? (
              <p className="font-nunito text-sm text-muted-foreground">No security events recorded yet.</p>
            ) : (
              securityEvents.map((e, i) => {
                const meta = SECURITY_EVENTS[e.event] || { label: e.event, tone: "secondary" };
                return (
                  <div
                    key={`${e.ts}-${i}`}
                    data-testid={`admin-security-item-${i}`}
                    className="rounded-xl border-2 border-border bg-card p-3.5"
                  >
                    <div className="mb-1.5 flex flex-wrap items-center gap-2">
                      <Badge tone={meta.tone}>{meta.label}</Badge>
                      <span className="font-nunito text-xs text-muted-foreground">
                        {e.ts ? new Date(e.ts).toLocaleString() : ""}
                      </span>
                    </div>
                    <dl className="grid gap-0.5 font-mono text-xs text-muted-foreground">
                      {e.email && <div className="flex gap-2"><dt className="shrink-0 text-foreground">email:</dt><dd className="break-all">{e.email}</dd></div>}
                      {e.user_id && <div className="flex gap-2"><dt className="shrink-0 text-foreground">user_id:</dt><dd className="break-all">{e.user_id}</dd></div>}
                      {e.scope && <div className="flex gap-2"><dt className="shrink-0 text-foreground">scope:</dt><dd>{e.scope}</dd></div>}
                      {e.ip && <div className="flex gap-2"><dt className="shrink-0 text-foreground">ip:</dt><dd className="break-all">{e.ip}</dd></div>}
                      {e.ua && <div className="flex gap-2"><dt className="shrink-0 text-foreground">agent:</dt><dd className="break-all">{e.ua}</dd></div>}
                    </dl>
                  </div>
                );
              })
            )}
          </div>
        </div>
  );
}
