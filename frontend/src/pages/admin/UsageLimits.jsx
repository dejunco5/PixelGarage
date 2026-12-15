import { AlertTriangle, ShieldAlert, Gauge } from "lucide-react";

const fmtWhen = (iso) => (iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "—");
const fmtAgo = (iso) => {
  if (!iso) return "—";
  const m = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  return m < 1 ? "just now" : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`;
};
const TONE = {
  ok: { text: "text-emerald-600", bar: "bg-emerald-500" },
  warning: { text: "text-amber-600", bar: "bg-amber-500" },
  critical: { text: "text-destructive", bar: "bg-destructive" },
};

function WarningBanner({ w }) {
  const red = w.level === "critical";
  const Icon = red ? ShieldAlert : AlertTriangle;
  const detail = [
    w.percent != null && `${w.percent}% used${w.window ? ` (${w.window})` : ""}`,
    w.reason,
    w.reset_at && `resets ${fmtWhen(w.reset_at)}`,
  ].filter(Boolean).join(" · ");
  return (
    <div data-testid={`usage-warning-${w.provider}`} data-level={w.level}
      className={`flex items-start gap-3 rounded-xl border-2 p-4 ${red ? "border-destructive/50 bg-destructive/10" : "border-amber-500/50 bg-amber-500/10"}`}>
      <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${red ? "text-destructive" : "text-amber-600"}`} />
      <div>
        <p className={`font-fredoka text-sm font-bold ${red ? "text-destructive" : "text-amber-700"}`}>
          {red ? "Limit reached" : w.kind === "spike" ? "Unusual spike" : "Approaching limit"} — {w.name}
        </p>
        <p className="font-nunito text-xs text-muted-foreground">{detail}</p>
        {w.hint && <p data-testid={`usage-warning-hint-${w.provider}`} className="font-nunito text-xs font-semibold text-foreground">{w.hint}</p>}
      </div>
    </div>
  );
}

export function UsageWarnings({ warnings }) {
  if (!warnings?.length) return null;
  return <div data-testid="usage-warnings" className="space-y-2">{warnings.map((w) => <WarningBanner key={w.provider} w={w} />)}</div>;
}

function Meter({ testid, label, percent, level, sub }) {
  const tone = TONE[level] || TONE.ok;
  return (
    <div data-testid={testid} className="space-y-1">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 font-nunito text-xs text-muted-foreground">
        <span className="font-semibold text-foreground">{label}</span>
        <span className={`font-vt323 text-[12px] uppercase tracking-wider ${percent == null ? "" : tone.text}`}>{percent == null ? "used only" : `${percent}%`}</span>
      </div>
      {percent != null && (
        <div className="h-2 overflow-hidden rounded-full bg-muted"><div className={`h-full ${tone.bar}`} style={{ width: `${Math.min(100, percent)}%` }} /></div>
      )}
      <p className="font-nunito text-[11px] text-muted-foreground">{sub}</p>
    </div>
  );
}

function ProviderRow({ row }) {
  return (
    <div data-testid={`usage-row-${row.provider}`} className="space-y-2 border-t-2 border-border/60 pt-3 first:border-t-0 first:pt-0">
      <p className="font-fredoka text-sm font-semibold text-foreground">{row.name}</p>
      {row.no_data ? (
        <p data-testid={`usage-nodata-${row.provider}`} className="font-nunito text-xs text-muted-foreground">No data yet</p>
      ) : null}
      {row.provider === "openai" && ["missing", "invalid", "error"].includes(row.admin_key) && (
        <p data-testid="usage-openai-admin-key" className="font-nunito text-[11px] font-semibold text-amber-700">
          {row.admin_key === "error" ? "Usage read failed — will retry within the hour" : "Admin key missing/invalid"} — only 429s (limit or quota hit) show up here.
        </p>
      )}
      {row.no_data ? null : row.windows.length ? (
        row.windows.map((w) => (
          <Meter key={w.window} testid={`usage-window-${row.provider}-${w.window}`} percent={w.percent} level={w.level}
            label={`${w.window}${w.long_window ? "" : " · short window (not alerted)"}`}
            sub={`${w.used.toLocaleString()}${w.limit ? ` of ${w.limit.toLocaleString()}` : ""} ${w.window === "month" ? "tokens " : ""}used${w.requests != null ? ` (${w.requests.toLocaleString()} requests)` : ""}${w.today_tokens != null ? ` · today ${w.today_tokens.toLocaleString()} vs ~${Math.round(w.avg7 || 0).toLocaleString()}/day` : ""} · resets ${fmtWhen(w.reset_at)} · updated ${fmtAgo(w.updated_at)}`} />
        ))
      ) : row.percent != null ? (
        <Meter testid={`usage-window-${row.provider}`} label="storage" percent={row.percent} level={row.level} sub="from the storage gauge above" />
      ) : null}
      {row.last_429 && <p className="font-nunito text-xs font-semibold text-destructive">429 {row.last_429.type} · {fmtAgo(row.last_429.at)}</p>}
    </div>
  );
}

export function UsageLimitsCard({ data }) {
  return (
    <div data-testid="admin-usage-limits-card" className="rounded-xl border-2 border-border bg-card p-4">
      <div className="mb-3 flex items-center gap-2 text-muted-foreground">
        <Gauge className="h-4 w-4" /><span className="font-fredoka text-sm font-semibold">Usage limits</span>
        <span className="font-vt323 text-[11px] uppercase tracking-wider">{data.env}</span>
      </div>
      <div className="space-y-3">{data.rows.map((r) => <ProviderRow key={r.provider} row={r} />)}</div>
    </div>
  );
}
