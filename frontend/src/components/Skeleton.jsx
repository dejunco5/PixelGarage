// Chunky cozy loading skeletons — pulsing blocks that mirror the real content's
// shape so layout doesn't jump on load. `animate-pulse` is auto-disabled under
// the global `.reduce-motion` rule in index.css.

export function Skeleton({ className = "" }) {
  return <div aria-hidden="true" className={`animate-pulse rounded-lg bg-muted ${className}`} />;
}

// A grid of stat-card placeholders (mirrors the Community Pulse grid).
export function SkeletonStatGrid({ count = 5 }) {
  return (
    <div
      data-testid="skeleton-stats"
      className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5"
      role="status"
      aria-label="Loading"
    >
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="rounded-2xl border-2 border-border bg-card p-4">
          <Skeleton className="mb-3 h-8 w-8 rounded-lg" />
          <Skeleton className="mb-2 h-3 w-16" />
          <Skeleton className="h-5 w-20" />
        </div>
      ))}
    </div>
  );
}

// A stack of leaderboard-row placeholders.
export function SkeletonRows({ count = 5 }) {
  return (
    <div
      data-testid="skeleton-rows"
      className="flex flex-col gap-1.5"
      role="status"
      aria-label="Loading"
    >
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="flex items-center gap-3 rounded-xl border-2 border-border bg-card px-3 py-2">
          <Skeleton className="h-6 w-6 rounded-full" />
          <Skeleton className="h-7 w-7 rounded-full" />
          <Skeleton className="h-4 flex-1" />
          <Skeleton className="h-4 w-10" />
        </div>
      ))}
    </div>
  );
}

// A single flip-card sized placeholder (Community vehicle preview dialog).
export function SkeletonCard({ className = "" }) {
  return (
    <div
      data-testid="skeleton-card"
      className={`rounded-2xl border-2 border-border bg-card p-3 ${className}`}
      role="status"
      aria-label="Loading"
    >
      <Skeleton className="mb-3 h-48 w-full rounded-xl" />
      <Skeleton className="mb-2 h-4 w-2/3" />
      <Skeleton className="h-3 w-1/2" />
    </div>
  );
}

// A responsive grid of flip-card placeholders (Community feed).
export function SkeletonFeedGrid({ count = 6 }) {
  return (
    <div
      data-testid="skeleton-feed-grid"
      className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
      role="status"
      aria-label="Loading"
    >
      {Array.from({ length: count }).map((_, i) => (
        <SkeletonCard key={i} className="min-h-80" />
      ))}
    </div>
  );
}

// Profile header + stat tiles + collection grid placeholder.
export function SkeletonProfile() {
  return (
    <div data-testid="skeleton-profile" role="status" aria-label="Loading" className="space-y-6">
      <div className="card-cozy flex items-center gap-4 p-6">
        <Skeleton className="h-20 w-20 shrink-0 rounded-2xl" />
        <div className="min-w-0 flex-1">
          <Skeleton className="mb-2 h-6 w-48" />
          <Skeleton className="h-4 w-64" />
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="rounded-2xl border-2 border-border bg-card p-4">
            <Skeleton className="mb-2 h-3 w-16" />
            <Skeleton className="h-6 w-12" />
          </div>
        ))}
      </div>
      <SkeletonFeedGrid count={6} />
    </div>
  );
}

// Matches the SpotlightCard layout (icon chip + eyebrow + title + blurb + cta).
export function SkeletonSpotlight({ className = "" }) {
  return (
    <div
      data-testid="skeleton-spotlight"
      className={`flex h-full flex-col rounded-2xl border-2 border-b-4 border-border bg-card p-5 ${className}`}
      role="status"
      aria-label="Loading"
    >
      <div className="flex items-start gap-4">
        <Skeleton className="h-11 w-11 shrink-0 rounded-2xl" />
        <div className="min-w-0 flex-1">
          <Skeleton className="mb-2 h-3 w-28" />
          <Skeleton className="mb-3 h-5 w-40" />
          <Skeleton className="mb-2 h-3 w-full" />
          <Skeleton className="mb-4 h-3 w-3/4" />
          <Skeleton className="h-4 w-32" />
        </div>
      </div>
    </div>
  );
}
