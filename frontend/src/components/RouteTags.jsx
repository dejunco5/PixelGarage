import { ROUTE_TAGS, ROUTE_TAG_MAP, MAX_ROUTE_TAGS } from "@/lib/routeTags";

// Read-only display of a route's vibe tags.
export function RouteTagChips({ tags, className = "" }) {
  if (!tags || !tags.length) return null;
  return (
    <div className={`flex flex-wrap gap-1.5 ${className}`} data-testid="route-tag-chips">
      {tags.map((t) => (
        <span
          key={t}
          data-testid={`route-tag-${t}`}
          className="rounded-full border-2 border-primary/40 bg-primary/10 px-2 py-0.5 font-fredoka text-[11px] font-semibold text-primary"
        >
          {ROUTE_TAG_MAP[t] || t}
        </span>
      ))}
    </div>
  );
}

// Editable multi-select of vibe tags (capped at MAX_ROUTE_TAGS).
export function RouteTagSelector({ value = [], onChange, max = MAX_ROUTE_TAGS }) {
  const toggle = (id) => {
    if (value.includes(id)) onChange(value.filter((x) => x !== id));
    else if (value.length < max) onChange([...value, id]);
  };
  return (
    <div className="flex flex-wrap gap-2" data-testid="route-tag-selector">
      {ROUTE_TAGS.map((t) => {
        const active = value.includes(t.id);
        return (
          <button
            key={t.id}
            type="button"
            data-testid={`route-tag-toggle-${t.id}`}
            onClick={() => toggle(t.id)}
            aria-pressed={active}
            className={`rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors duration-150 ${
              active
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
            }`}
          >
            {t.label}
          </button>
        );
      })}
    </div>
  );
}
