import { useEffect, useRef } from "react";
import { Car, Route as RouteIcon } from "lucide-react";

// Segmented toggle to switch a page between vehicle and route views. Pills keep the same gap as Community's
// Feed / Discover / News / Encyclopedia row (gap-1) and never shrink below their label (the old equal-width
// flex-1 squeezed "Landmarks" at 320–390 px). Rows of 4+ drop their icons on phones so they fit; if a row still
// can't fit (≈320 px) it scrolls sideways and keeps the selected pill in view.
export default function CategoryToggle({ value, onChange, counts, options, testid = "category-toggle" }) {
  const opts = options || [
    { id: "vehicles", label: "Vehicles", Icon: Car },
    { id: "routes", label: "Routes", Icon: RouteIcon },
  ];
  const dense = opts.length >= 4;
  const rowRef = useRef(null);
  useEffect(() => {
    const row = rowRef.current;
    const on = row?.querySelector(".is-on");
    if (on && row.scrollWidth > row.clientWidth) row.scrollLeft = Math.max(0, on.offsetLeft - (row.clientWidth - on.offsetWidth) / 2);
  }, [value]);
  return (
    <div
      ref={rowRef}
      data-testid={testid}
      className="relative flex w-full gap-1 overflow-x-auto rounded-xl border-2 border-border bg-card p-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden sm:inline-flex sm:w-auto"
    >
      {opts.map((o) => {
        const active = value === o.id;
        const count = counts ? counts[o.id] : null;
        return (
          <button
            key={o.id}
            data-testid={`${testid}-${o.id}`}
            onClick={() => onChange(o.id)}
            className={`pill-cozy flex-auto justify-center whitespace-nowrap sm:flex-initial${active ? " is-on" : ""}`}
          >
            <o.Icon className={`h-4 w-4 shrink-0${dense ? " max-sm:hidden" : ""}`} />
            {o.label}
            {count != null && (
              <span
                data-testid={`${testid}-${o.id}-count`}
                className={`ml-0.5 min-w-[1.375rem] rounded-full border-2 px-1.5 py-0.5 text-center font-data text-fine font-bold leading-none ${
                  active
                    ? "border-primary-foreground/40 bg-primary-foreground/20 text-primary-foreground"
                    : "border-border bg-muted text-foreground"
                }`}
              >
                {count}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
