// Standardized page header: icon chip + H1 + one-line subtitle (+ optional action).
// Keeps every top-level page scannable and visually consistent.
export default function PageHeader({ icon: Icon, title, subtitle, testid, action }) {
  return (
    <div data-testid={testid} className="mb-8">
      <div className="mb-2 flex items-center gap-3">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
          <Icon className="h-5 w-5" />
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
          {title}
        </h1>
        {action && <div className="ml-auto">{action}</div>}
      </div>
      {subtitle && (
        <p className="max-w-2xl font-nunito text-base text-muted-foreground">{subtitle}</p>
      )}
    </div>
  );
}
