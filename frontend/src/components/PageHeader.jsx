// Standardized page header: icon chip + H1 + one-line subtitle (+ optional action).
// Keeps every top-level page scannable and visually consistent.
export default function PageHeader({ icon: Icon, title, subtitle, testid, action }) {
  return (
    <div data-testid={testid} className="mb-8">
      <div className="mb-2 flex items-center gap-3">
        <span data-testid="page-header-icon" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-muted text-foreground">
          <Icon className="icon-lg" />
        </span>
        <h1 className="font-fredoka text-page font-bold tracking-tight text-foreground">
          {title}
        </h1>
        {action && <div className="ml-auto">{action}</div>}
      </div>
      {subtitle && (
        <p className="max-w-2xl font-nunito text-sub text-muted-foreground">{subtitle}</p>
      )}
    </div>
  );
}
