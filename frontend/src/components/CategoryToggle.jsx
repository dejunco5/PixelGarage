import { Car, Route as RouteIcon } from "lucide-react";

// Segmented toggle to switch a page between vehicle and route views.
export default function CategoryToggle({ value, onChange, testid = "category-toggle" }) {
  const opts = [
    { id: "vehicles", label: "Vehicles", Icon: Car },
    { id: "routes", label: "Routes", Icon: RouteIcon },
  ];
  return (
    <div
      data-testid={testid}
      className="inline-flex rounded-xl border-2 border-border bg-card p-1"
    >
      {opts.map((o) => {
        const active = value === o.id;
        return (
          <button
            key={o.id}
            data-testid={`${testid}-${o.id}`}
            onClick={() => onChange(o.id)}
            className={`flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 font-fredoka text-sm font-semibold transition-colors duration-150 ${
              active
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            <o.Icon className="h-4 w-4" />
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
