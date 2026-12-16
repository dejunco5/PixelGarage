import { Link } from "react-router-dom";

const NUMERIC = /^([#+\-–]?\d|—$)/;

// The one dashboard stat box (Phase 18): big data-font value, small data-font label, optional dictionary icon,
// optional link (`to`) or action (`onClick`), and an empty state. `size="sm"` = compact (icon inline with label).
// Text values (a make, a name) use the heading font; numbers use the data font.
export function StatBox({ icon: Icon, label, value, sub, to, onClick, title, empty = "—", size = "md", active, testid, className = "", children }) {
  const isEmpty = value == null || value === "";
  const shown = isEmpty ? empty : value;
  const voice = NUMERIC.test(String(shown)) ? "font-data" : "font-fredoka font-bold";
  const sm = size === "sm";
  const labelEl = (
    <span className="flex min-w-0 items-center gap-1.5 font-data text-detail text-muted-foreground">
      {sm && Icon && <Icon className="icon-md shrink-0" />}
      <span className="truncate">{label}</span>
      {(to || onClick) && <span aria-hidden="true" className="text-primary">›</span>}
    </span>
  );
  const body = (
    <>
      {!sm && Icon && (
        <span className="flex h-9 w-9 items-center justify-center rounded-xl border-2 border-border bg-muted text-muted-foreground">
          <Icon className="icon-md" />
        </span>
      )}
      {sm && labelEl}
      <span data-testid={testid ? `${testid}-value` : undefined}
        className={`truncate leading-tight ${voice} ${sm ? "text-section" : "text-page"} ${isEmpty ? "text-muted-foreground" : "text-foreground"}`}>
        {shown}
      </span>
      {!sm && labelEl}
      {sub && <span data-testid={testid ? `${testid}-sub` : undefined} className="truncate font-data text-detail text-muted-foreground">{sub}</span>}
      {children}
    </>
  );
  const cls = `card-cozy relative flex min-w-0 flex-col text-left ${sm ? "gap-1 p-3" : "gap-2 p-4"} ${active ? "ring-2 ring-primary" : ""} ${className}`;
  const tap = "tap-surface transition-transform duration-150 hover:-translate-y-0.5";
  if (to) return <Link to={to} title={title} data-testid={testid} className={`${tap} ${cls}`}>{body}</Link>;
  if (onClick) return <button type="button" title={title} onClick={onClick} data-testid={testid} aria-pressed={active} className={`${tap} ${cls}`}>{body}</button>;
  return <div title={title} data-testid={testid} className={cls}>{body}</div>;
}
