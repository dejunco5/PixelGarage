import { useState, useEffect, cloneElement } from "react";
import { SlidersHorizontal, RotateCcw } from "lucide-react";
import { Popover, PopoverTrigger, PopoverContent } from "@/components/ui/popover";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle,
} from "@/components/ui/drawer";

// Simple matchMedia hook so mobile gets a bottom sheet, desktop a popover.
function useIsMobile(breakpoint = 640) {
  const [mobile, setMobile] = useState(
    typeof window !== "undefined" ? window.innerWidth < breakpoint : false
  );
  useEffect(() => {
    const mq = window.matchMedia(`(max-width: ${breakpoint - 1}px)`);
    const on = () => setMobile(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [breakpoint]);
  return mobile;
}

// Reusable Filter & Sort control.
// sections: [{ key, label, options:[{id,label,count?,Icon?}], value, onChange, defaultId? }]
export default function FilterSortMenu({ sections, activeCount = 0, testid = "filter-sort" }) {
  const isMobile = useIsMobile();
  const [open, setOpen] = useState(false);
  const isDirty = (s) =>
    s.defaultId != null && (s.multi ? (s.value?.length || 0) > 0 : s.value !== s.defaultId);
  const dirty = sections.some(isDirty);
  const resetAll = () => {
    sections.forEach((s) => {
      if (!isDirty(s)) return;
      s.onChange(s.multi ? [] : s.defaultId);
    });
  };

  // Multi-select toggle: "All" clears; "__any__" / "__none__" are exclusive (tap again to clear);
  // any specific pick toggles in/out and drops them. Nothing selected = no filter.
  const EXCLUSIVE = ["__any__", "__none__"];
  const toggleMulti = (section, id) => {
    const cur = Array.isArray(section.value) ? section.value : [];
    if (id === section.defaultId) return section.onChange([]);
    if (EXCLUSIVE.includes(id)) return section.onChange(cur.includes(id) ? [] : [id]);
    const next = cur.filter((x) => !EXCLUSIVE.includes(x));
    section.onChange(next.includes(id) ? next.filter((x) => x !== id) : [...next, id]);
  };

  const trigger = (
    <button
      data-testid={`${testid}-trigger`}
      className="btn-ghost-cozy relative flex shrink-0 items-center gap-2 whitespace-nowrap px-4 py-2 text-sm"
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
  );

  const resetBtn = dirty && (
    <button
      data-testid={`${testid}-reset`}
      onClick={resetAll}
      className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-primary transition-opacity hover:opacity-70"
    >
      <RotateCcw className="h-3.5 w-3.5" /> Reset filters
    </button>
  );

  const body = (
    <div className="space-y-5">
      {sections.map((section) => (
        <div key={section.key} data-testid={`${testid}-section-${section.key}`}>
          <p className="mb-2 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
            {section.label}
          </p>
          <div className="flex flex-wrap gap-2">
            {section.options.map((opt) => {
              const active = section.multi
                ? (opt.id === section.defaultId
                    ? (section.value?.length || 0) === 0
                    : (section.value || []).includes(opt.id))
                : section.value === opt.id;
              // "All" options never carry an icon or a count.
              const isAll = opt.id === "all" || opt.id === section.defaultId;
              const Icon = isAll ? null : opt.Icon;
              return (
                <button
                  key={opt.id}
                  data-testid={`${testid}-${section.key}-${opt.id}`}
                  onClick={() => (section.multi ? toggleMulti(section, opt.id) : section.onChange(opt.id))}
                  className={`flex items-center gap-1.5 rounded-full border-2 px-3 py-1.5 font-fredoka text-sm font-medium transition-colors duration-150 ${
                    active
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`}
                >
                  {Icon && <Icon className="h-3.5 w-3.5" />}
                  {opt.label}
                  {!isAll && opt.count != null && <span className="opacity-70">{opt.count}</span>}
                </button>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );

  if (isMobile) {
    return (
      <>
        {cloneElement(trigger, { onClick: () => setOpen(true) })}
        <Drawer open={open} onOpenChange={setOpen}>
          <DrawerContent data-no-ptr data-testid={`${testid}-panel`} className="max-h-[85vh]">
            <DrawerHeader className="flex flex-row items-center justify-between px-4 pb-2 pt-0">
              <DrawerTitle className="font-fredoka text-lg font-bold text-foreground">
                Filter &amp; Sort
              </DrawerTitle>
              {resetBtn}
            </DrawerHeader>
            <div data-no-ptr className="overflow-y-auto overscroll-contain px-4 pb-8">{body}</div>
          </DrawerContent>
        </Drawer>
      </>
    );
  }

  return (
    <Popover>
      <PopoverTrigger asChild>{trigger}</PopoverTrigger>
      <PopoverContent
        align="end"
        collisionPadding={12}
        data-testid={`${testid}-panel`}
        style={{ maxHeight: "min(70vh, var(--radix-popover-content-available-height))" }}
        className="w-80 max-w-[calc(100vw-1.5rem)] overflow-y-auto overscroll-contain rounded-2xl border-2 border-border p-4"
      >
        {dirty && <div className="mb-3 flex justify-end">{resetBtn}</div>}
        {body}
      </PopoverContent>
    </Popover>
  );
}
