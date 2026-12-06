import { X, RotateCcw } from "lucide-react";

// Renders removable chips for any filter/sort section whose value differs from
// its default, plus a "Reset all" button. Reuses the same `sections` array that
// drives FilterSortMenu so the two stay perfectly in sync.
export default function ActiveFilterChips({ sections, testid = "active-filters" }) {
  const active = sections
    .map((s) => {
      if (s.defaultId == null || s.value === s.defaultId) return null;
      const opt = s.options?.find((o) => o.id === s.value);
      return { section: s, label: opt?.label ?? s.value };
    })
    .filter(Boolean);

  if (active.length === 0) return null;

  const resetAll = () =>
    sections.forEach((s) => {
      if (s.defaultId != null && s.value !== s.defaultId) s.onChange(s.defaultId);
    });

  return (
    <div data-testid={testid} className="mb-6 flex flex-wrap items-center gap-2">
      {active.map(({ section, label }) => (
        <button
          key={section.key}
          data-testid={`${testid}-chip-${section.key}`}
          onClick={() => section.onChange(section.defaultId)}
          className="flex items-center gap-1.5 rounded-full border-2 border-primary bg-primary/10 px-3 py-1 font-fredoka text-xs font-semibold text-primary transition-colors duration-150 hover:bg-primary/20"
          title={`Clear ${section.label} filter`}
        >
          <span className="font-vt323 uppercase tracking-wider opacity-70">{section.label}:</span>
          {label}
          <X className="h-3.5 w-3.5" />
        </button>
      ))}
      <button
        data-testid={`${testid}-reset-all`}
        onClick={resetAll}
        className="flex items-center gap-1.5 rounded-full border-2 border-border bg-card px-3 py-1 font-fredoka text-xs font-semibold text-muted-foreground transition-colors duration-150 hover:bg-muted hover:text-foreground"
      >
        <RotateCcw className="h-3.5 w-3.5" /> Reset all
      </button>
    </div>
  );
}
