import { useState, useEffect, useCallback } from "react";
import { toast } from "sonner";
import { Package, RefreshCw, Loader2, ArrowUpCircle, AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert, ExternalLink, Mail } from "lucide-react";
import api from "@/lib/api";

const STATUS = {
  major_outdated: { label: "Major update", tone: "text-destructive", dot: "bg-destructive", Icon: AlertTriangle },
  outdated:       { label: "Update",       tone: "text-amber-600",   dot: "bg-amber-500",  Icon: ArrowUpCircle },
  unknown:        { label: "Unknown",      tone: "text-muted-foreground", dot: "bg-muted-foreground/50", Icon: HelpCircle },
  up_to_date:     { label: "Up to date",   tone: "text-emerald-600", dot: "bg-emerald-500", Icon: CheckCircle2 },
};

const SEV_TONE = {
  CRITICAL: "bg-destructive text-white",
  HIGH: "bg-destructive/15 text-destructive",
  MODERATE: "bg-amber-500/15 text-amber-600",
  MEDIUM: "bg-amber-500/15 text-amber-600",
  LOW: "bg-muted text-muted-foreground",
};

function SummaryChip({ label, value, tone }) {
  return (
    <div className="rounded-lg border-2 border-border bg-card px-3 py-2 text-center">
      <p className={`font-fredoka text-lg font-bold leading-none ${tone}`}>{value}</p>
      <p className="mt-1 font-vt323 text-[10px] uppercase tracking-wider text-muted-foreground">{label}</p>
    </div>
  );
}

function DepList({ title, rows, summary, updatesOnly }) {
  const list = updatesOnly
    ? rows.filter((r) => r.status === "outdated" || r.status === "major_outdated" || r.vulnerable)
    : rows;
  return (
    <div className="space-y-3" data-testid={`deps-${title.toLowerCase()}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-fredoka text-base font-bold text-foreground">{title} <span className="font-nunito text-sm text-muted-foreground">({summary.total})</span></h3>
        <div className="grid grid-cols-5 gap-2">
          <SummaryChip label="Vuln" value={summary.vulnerable} tone={summary.vulnerable > 0 ? "text-destructive" : "text-emerald-600"} />
          <SummaryChip label="Major" value={summary.major_outdated} tone="text-destructive" />
          <SummaryChip label="Update" value={summary.outdated} tone="text-amber-600" />
          <SummaryChip label="Current" value={summary.up_to_date} tone="text-emerald-600" />
          <SummaryChip label="Unknown" value={summary.unknown} tone="text-muted-foreground" />
        </div>
      </div>
      <div className="flex flex-col gap-1.5">
        {list.length === 0 ? (
          <p className="font-nunito text-sm text-muted-foreground">
            {updatesOnly ? "Everything is up to date. 🎉" : "No packages found."}
          </p>
        ) : list.map((r) => {
          const s = STATUS[r.status] || STATUS.unknown;
          const Icon = s.Icon;
          const sev = (r.max_severity || "").toUpperCase();
          return (
            <div
              key={r.name}
              data-testid={`dep-row-${r.name}`}
              className={`flex flex-col gap-1.5 rounded-lg border-2 px-3 py-2 ${r.vulnerable ? "border-destructive/50 bg-destructive/5" : "border-border bg-card"}`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  {r.vulnerable
                    ? <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-destructive" />
                    : <span className={`inline-block h-2 w-2 shrink-0 rounded-full ${s.dot}`} />}
                  <span className="truncate font-mono text-sm text-foreground">{r.name}</span>
                  {r.vulnerable && sev && (
                    <span className={`shrink-0 rounded px-1.5 py-0.5 font-vt323 text-[10px] uppercase tracking-wider ${SEV_TONE[sev] || SEV_TONE.LOW}`}>{sev}</span>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs text-muted-foreground">
                    {r.installed}
                    {r.status !== "up_to_date" && r.latest && (
                      <> <span className="text-muted-foreground/50">→</span> <span className={s.tone}>{r.latest}</span></>
                    )}
                  </span>
                  <span className={`flex items-center gap-1 ${s.tone}`}>
                    <Icon className="h-3.5 w-3.5" />
                    <span className="hidden font-vt323 text-[11px] uppercase tracking-wider sm:inline">{s.label}</span>
                  </span>
                </div>
              </div>
              {r.vulnerable && (
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1 pl-5">
                  {r.advisories.map((a) => (
                    <a
                      key={a.id}
                      href={a.url}
                      target="_blank"
                      rel="noreferrer"
                      data-testid={`dep-advisory-${a.id}`}
                      className="flex items-center gap-1 font-mono text-[11px] text-destructive underline decoration-dotted hover:opacity-80"
                      title={a.summary || a.id}
                    >
                      {a.id} <ExternalLink className="h-3 w-3" />
                    </a>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function DependenciesTab() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [updatesOnly, setUpdatesOnly] = useState(false);

  const load = useCallback(async (refresh = false) => {
    setLoading(true);
    try {
      const { data } = await api.get(`/admin/dependencies?refresh=${refresh}`, { timeout: 90000 });
      setReport(data);
    } catch {
      toast.error("Couldn't load the dependency report.");
    } finally {
      setLoading(false);
    }
  }, []);

  const [emailing, setEmailing] = useState(false);
  const sendReport = useCallback(async () => {
    setEmailing(true);
    try {
      const { data } = await api.post("/admin/dependencies/send-report", {}, { timeout: 90000 });
      if (data?.sent) {
        toast.success(`Report emailed to ${data.email}${data.vulnerable ? ` (${data.vulnerable} vulnerable)` : ""}`);
      } else {
        toast.error("Couldn't send the report — no admin inbox configured.");
      }
    } catch {
      toast.error("Couldn't send the dependency report email.");
    } finally {
      setEmailing(false);
    }
  }, []);

  useEffect(() => { load(false); }, [load]);

  const totalUpdates = report
    ? report.summary.python.outdated + report.summary.python.major_outdated +
      report.summary.node.outdated + report.summary.node.major_outdated
    : 0;
  const totalVulns = report ? report.summary.python.vulnerable + report.summary.node.vulnerable : 0;

  return (
    <div data-testid="admin-deps-panel" className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-fredoka text-lg font-bold text-foreground">
          <Package className="h-5 w-5 text-primary" /> Dependencies
          {report && (
            <>
              {totalVulns > 0 && (
                <span data-testid="deps-vuln-total" className="ml-1 rounded-full bg-destructive px-2 py-0.5 font-vt323 text-[11px] uppercase tracking-wider text-white">
                  {totalVulns} vuln{totalVulns === 1 ? "" : "s"}
                </span>
              )}
              <span data-testid="deps-updates-total" className={`ml-1 rounded-full px-2 py-0.5 font-vt323 text-[11px] uppercase tracking-wider ${totalUpdates > 0 ? "bg-amber-500/15 text-amber-600" : "bg-emerald-500/15 text-emerald-600"}`}>
                {totalUpdates > 0 ? `${totalUpdates} updates` : "all current"}
              </span>
            </>
          )}
        </h2>
        <div className="flex items-center gap-3">
          {report?.generated_at_iso && (
            <span className="font-nunito text-xs text-muted-foreground">
              {report.cached ? "cached" : "fresh"} · {new Date(report.generated_at_iso).toLocaleString()}
            </span>
          )}
          <label className="flex cursor-pointer items-center gap-1.5 font-nunito text-xs text-muted-foreground">
            <input
              type="checkbox"
              data-testid="deps-updates-only"
              checked={updatesOnly}
              onChange={(e) => setUpdatesOnly(e.target.checked)}
              className="h-3.5 w-3.5 accent-primary"
            />
            Updates only
          </label>
          <button
            data-testid="deps-refresh"
            onClick={() => load(true)}
            disabled={loading}
            className="flex items-center gap-1.5 rounded-lg border-2 border-border bg-card px-3 py-1.5 font-fredoka text-xs font-semibold text-muted-foreground transition-colors hover:bg-muted disabled:opacity-60"
          >
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />} Re-check
          </button>
          <button
            data-testid="deps-email-report"
            onClick={sendReport}
            disabled={emailing}
            className="flex items-center gap-1.5 rounded-lg border-2 border-primary bg-primary/10 px-3 py-1.5 font-fredoka text-xs font-semibold text-primary transition-colors hover:bg-primary/20 disabled:opacity-60"
          >
            {emailing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Mail className="h-3.5 w-3.5" />} Email report
          </button>
        </div>
      </div>

      <p className="font-nunito text-xs text-muted-foreground">
        An automated summary of outdated packages and any new OSV advisories is emailed to the admin inbox every Monday. Use “Email report” to send one now.
      </p>

      {!report ? (
        <div className="flex h-40 flex-col items-center justify-center gap-2">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
          <p className="font-nunito text-sm text-muted-foreground">Checking PyPI, npm &amp; OSV.dev for updates and advisories…</p>
        </div>
      ) : (
        <div className="space-y-8">
          {totalVulns > 0 && (
            <div data-testid="deps-vuln-banner" className="flex items-start gap-3 rounded-xl border-2 border-destructive/50 bg-destructive/10 p-4">
              <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-destructive" />
              <div>
                <p className="font-fredoka text-sm font-bold text-destructive">
                  {totalVulns} package{totalVulns === 1 ? "" : "s"} with a known security advisory
                </p>
                <p className="font-nunito text-xs text-muted-foreground">
                  Patch these first — they have a published CVE/GHSA (via OSV.dev). Flagged rows are pinned to the top with advisory links.
                </p>
              </div>
            </div>
          )}
          <DepList title="Backend" rows={report.python} summary={report.summary.python} updatesOnly={updatesOnly} />
          <DepList title="Frontend" rows={report.node} summary={report.summary.node} updatesOnly={updatesOnly} />
          <p className="font-nunito text-xs text-muted-foreground">
            Tip: update backend packages by editing <span className="font-mono">requirements.txt</span> and reinstalling; frontend via <span className="font-mono">yarn add pkg@version</span>. Test after any major-version bump. Advisories sourced from OSV.dev.
          </p>
        </div>
      )}
    </div>
  );
}
