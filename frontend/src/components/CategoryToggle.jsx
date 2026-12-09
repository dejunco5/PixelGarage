import { Car, Route as RouteIcon } from "lucide-react";

// Segmented toggle to switch a page between vehicle and route views.
export default function CategoryToggle({ value, onChange, counts, options, testid = "category-toggle" }) {
  const opts = options || [
    { id: "vehicles", label: "Vehicles", Icon: Car },
    { id: "routes", label: "Routes", Icon: RouteIcon },
  ];
  return (
    <div
      data-testid={testid}
      className="flex w-full sm:inline-flex sm:w-auto rounded-xl border-2 border-border bg-card p-1"
    >
      {opts.map((o) => {
        const active = value === o.id;
        const count = counts ? counts[o.id] : null;
        return (
          <button
            key={o.id}
            data-testid={`${testid}-${o.id}`}
            onClick={() => onChange(o.id)}
            className={`flex min-w-0 flex-1 sm:flex-initial items-center justify-center gap-1.5 whitespace-nowrap rounded-lg px-3.5 py-1.5 font-fredoka text-sm font-semibold transition-colors duration-150 ${
              active
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            <o.Icon className="h-4 w-4 shrink-0" />
            {o.label}
            {count != null && (
              <span
                data-testid={`${testid}-${o.id}-count`}
                className={`ml-0.5 min-w-[1.375rem] rounded-full border-2 px-1.5 py-0.5 text-center font-vt323 text-[11px] font-bold leading-none ${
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
