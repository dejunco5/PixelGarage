// Mini browser window used as the "picture" for each guide step.
export default function BrowserFrame({ url, children, testid }) {
  return (
    <div
      data-testid={testid}
      aria-hidden="true"
      className="overflow-hidden rounded-2xl border-2 border-b-4 border-border bg-card shadow-sm"
    >
      <div className="flex items-center gap-2 border-b-2 border-border bg-muted/60 px-3 py-2">
        <span className="h-2.5 w-2.5 rounded-full bg-destructive/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-warning/70" />
        <span className="h-2.5 w-2.5 rounded-full bg-success/70" />
        <span className="ml-2 flex-1 truncate rounded-md bg-background px-2 py-0.5 font-data text-fine text-muted-foreground">
          {url}
        </span>
      </div>
      <div className="relative min-h-[150px] p-4">{children}</div>
    </div>
  );
}

// Pulsing ring that points at the thing to click.
export function Tap({ className = "" }) {
  return (
    <span className={`pointer-events-none absolute flex h-7 w-7 ${className}`}>
      <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-muted" />
      <span className="relative inline-flex h-7 w-7 rounded-full border-2 border-border bg-muted" />
    </span>
  );
}
