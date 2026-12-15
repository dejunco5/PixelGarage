import { AlertTriangle, ShieldAlert, ShieldCheck, Mail } from "lucide-react";
import { plural } from "@/lib/utils";

const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString([], { month: "short", day: "numeric", year: "numeric" }) : "—");
const fmtAgo = (iso) => {
  if (!iso) return "—";
  const m = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  return m < 1 ? "Just now" : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} d ago`;
};
const num = (n) => (n ?? 0).toLocaleString();
const TEXT = { ok: "text-emerald-600", warning: "text-amber-600", critical: "text-destructive" };
const BAR = { ok: "bg-emerald-500", warning: "bg-amber-500", critical: "bg-destructive" };

// Same pattern as the critical ops banner: icon + bold title + one muted sentence per line.
export function AlertBanner({ testid, level = "critical", title, lines = [] }) {
  const red = level === "critical";
  const Icon = red ? ShieldAlert : AlertTriangle;
  return (
    <div data-testid={testid} data-level={level}
      className={`flex items-start gap-3 rounded-xl border-2 p-4 ${red ? "border-destructive/50 bg-destructive/10" : "border-amber-500/50 bg-amber-500/10"}`}>
      <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${red ? "text-destructive" : "text-amber-600"}`} />
      <div>
        <p className={`font-fredoka text-sm font-bold ${red ? "text-destructive" : "text-amber-700"}`}>{title}</p>
        {lines.filter(Boolean).map((l) => <p key={l} className="font-nunito text-xs text-muted-foreground">{l}</p>)}
      </div>
    </div>
  );
}

const PERIOD = { month: "this month's budget", monthly: "this month's limit", daily: "today's limit" };

function warningCopy(w, rows) {
  const row = rows.find((r) => r.provider === w.provider) || {};
  const win = (row.windows || []).find((x) => x.window === w.window);
  if (w.provider === "database" || w.provider === "object_storage") {
    return { title: `${w.name} is ${w.level === "critical" ? "almost full" : "filling up"}`, lines: [`${w.percent}% of the space is used.`, w.hint] };
  }
  if (w.kind === "spike") {
    const m = (row.windows || []).find((x) => x.window === "month") || {};
    return {
      title: `Unusual spike in ${w.name}`,
      lines: [`${plural(m.today_tokens, "token")} today, more than 5 times the 7-day average of about ${num(Math.round(m.avg7 || 0))} a day.`],
    };
  }
  if (row.last_429 && w.level === "critical" && w.percent == null) {
    return {
      title: `${w.name} hit its limit`,
      lines: [`The provider refused a request in the last hour (${row.last_429.type}).`, w.hint],
    };
  }
  const red = w.level === "critical";
  return {
    title: `${w.name} is ${red ? "at" : "close to"} its limit`,
    lines: [
      w.percent != null ? `${w.percent}% of ${PERIOD[w.window] || "the limit"} is used.` : null,
      win?.reset_at ? `Resets on ${fmtDate(win.reset_at)}.` : null,
      red ? w.hint : null,
    ],
  };
}

export function UsageWarnings({ usage }) {
  const warnings = usage?.warnings || [];
  if (!warnings.length) return null;
  return (
    <div data-testid="usage-warnings" className="space-y-3">
      {warnings.map((w) => {
        const c = warningCopy(w, usage.rows || []);
        return <AlertBanner key={w.provider} testid={`usage-warning-${w.provider}`} level={w.level} title={c.title} lines={c.lines} />;
      })}
    </div>
  );
}

function Detail({ label, value, tone }) {
  return (
    <div className="flex items-center justify-between gap-2 rounded-lg border-2 border-border bg-background/40 px-3 py-1.5">
      <span className="font-nunito text-sm text-foreground">{label}</span>
      <span className={`font-mono text-xs ${tone || "text-muted-foreground"}`}>{value}</span>
    </div>
  );
}

const SPEC = {
  openai: { Icon: ShieldCheck, main: "month", unit: "tokens", note: "(tokens this month)" },
  resend: { Icon: Mail, main: "monthly", unit: "emails", note: "(emails this month)" },
};

function UsageSection({ row }) {
  const spec = SPEC[row.provider];
  const main = (row.windows || []).find((w) => w.window === spec.main);
  const others = (row.windows || []).filter((w) => w !== main);
  const level = main?.level || "ok";
  const keyProblem = row.provider === "openai" && ["missing", "invalid", "error"].includes(row.admin_key);
  return (
    <div data-testid={`storage-usage-${row.provider}`} className="mt-4 border-t-2 border-border pt-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground">
          <spec.Icon className="h-4 w-4 text-primary" /> {row.name} <span className="font-nunito text-xs text-muted-foreground">{spec.note}</span>
        </p>
        {main ? (
          <span className="font-nunito text-sm">
            <span data-testid={`usage-used-${row.provider}`} className="font-bold text-foreground">{num(main.used)}</span>
            <span className="text-muted-foreground">{main.limit ? ` of ${num(main.limit)}` : " used"}</span>
            {main.percent != null && (
              <span className={`ml-2 font-vt323 text-[11px] uppercase tracking-wider ${TEXT[level]}`}>{main.percent}%</span>
            )}
          </span>
        ) : (
          <span data-testid={`usage-nodata-${row.provider}`} className="font-nunito text-xs text-muted-foreground">No data yet</span>
        )}
      </div>
      {main?.percent != null && (
        <div className="mb-2 h-3 w-full overflow-hidden rounded-full bg-muted">
          <div className={`h-full ${BAR[level]}`} style={{ width: `${Math.min(100, main.percent)}%` }} />
        </div>
      )}
      {main && (
        <div data-testid={`usage-details-${row.provider}`} className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
          <Detail label="Resets" value={fmtDate(main.reset_at)} />
          {main.today_tokens != null && (
            <Detail label="Today" value={plural(main.today_tokens, "token")} tone={main.spike ? "font-bold text-amber-600" : undefined} />
          )}
          {main.avg7 != null && <Detail label="7-day average" value={`${num(Math.round(main.avg7))} a day`} />}
          {main.requests != null && <Detail label="Requests" value={num(main.requests)} />}
          {others.map((w) => (
            <Detail key={w.window} label={w.window === "daily" ? "Today" : `Per ${w.window}`}
              value={`${num(w.used)}${w.limit ? ` of ${num(w.limit)}` : ""}`} />
          ))}
          <Detail label="Last checked" value={fmtAgo(main.updated_at)} />
        </div>
      )}
      {main && !main.limit && row.provider === "resend" && (
        <p className="mt-2 font-nunito text-[11px] text-muted-foreground">Set <span className="font-mono">RESEND_MONTHLY_LIMIT</span> to show the percentage used.</p>
      )}
      {keyProblem && (
        <p data-testid="usage-openai-admin-key" className="mt-2 font-nunito text-[11px] text-muted-foreground">
          {row.admin_key === "error" ? "The usage read failed and will be retried within the hour." : "The OpenAI admin key is missing or invalid."} Only rate-limit errors (429) are tracked.
        </p>
      )}
      {row.last_429 && (
        <p data-testid={`usage-429-${row.provider}`} className="mt-2 font-nunito text-[11px] text-destructive">
          Rate limit hit {fmtAgo(row.last_429.at).toLowerCase()} ({row.last_429.type}).
        </p>
      )}
    </div>
  );
}

export function UsageRows({ usage }) {
  if (!usage) return null;
  return (usage.rows || []).filter((r) => SPEC[r.provider]).map((r) => <UsageSection key={r.provider} row={r} />);
}
