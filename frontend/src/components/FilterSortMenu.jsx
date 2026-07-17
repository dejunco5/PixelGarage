import { SlidersHorizontal, RotateCcw } from "lucide-react";
import { Popover, PopoverTrigger, PopoverContent } from "@/components/ui/popover";

// Reusable Filter & Sort popover.
// sections: [{ key, label, options:[{id,label,count?,Icon?}], value, onChange, defaultId? }]
export default function FilterSortMenu({ sections, activeCount = 0, testid = "filter-sort" }) {
  const dirty = sections.some((s) => s.defaultId != null && s.value !== s.defaultId);
  const resetAll = () => {
    sections.forEach((s) => {
      if (s.defaultId != null && s.value !== s.defaultId) s.onChange(s.defaultId);
    });
  };
  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          data-testid={`${testid}-trigger`}
          className="relative flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-2 font-fredoka text-sm font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
        >
          <SlidersHorizontal className="h-4 w-4 text-primary" />
          Filter &amp; Sort
          {activeCount > 0 && (
            <span
              data-testid={`${testid}-active-count`}
              className="flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1.5 font-fredoka text-[11px] font-bold text-primary-foreground"
            >
              {activeCount}
            </span>
          )}
        </button>
      </PopoverTrigger>
      <PopoverContent
        align="end"
        collisionPadding={12}
        data-testid={`${testid}-panel`}
        className="max-h-[70vh] w-[calc(100vw-1.5rem)] max-w-sm overflow-y-auto rounded-2xl border-2 border-border p-4 sm:w-80"
      >
        {dirty && (
          <div className="mb-3 flex justify-end">
            <button
              data-testid={`${testid}-reset`}
              onClick={resetAll}
              className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-primary transition-opacity hover:opacity-70"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset filters
            </button>
          </div>
        )}
        <div className="space-y-5">
          {sections.map((section) => (
            <div key={section.key} data-testid={`${testid}-section-${section.key}`}>
              <p className="mb-2 font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
                {section.label}
              </p>
              <div className="flex flex-wrap gap-2">
                {section.options.map((opt) => {
                  const active = section.value === opt.id;
                  const Icon = opt.Icon;
                  return (
                    <button
                      key={opt.id}
                      data-testid={`${testid}-${section.key}-${opt.id}`}
                      onClick={() => section.onChange(opt.id)}
                      className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-fredoka text-sm font-medium transition-colors duration-150 ${
                        active
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
                      }`}
                    >
                      {Icon && <Icon className="h-3.5 w-3.5" />}
                      {opt.label}
                      {opt.count != null && <span className="opacity-70">{opt.count}</span>}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </PopoverContent>
    </Popover>
  );
}
