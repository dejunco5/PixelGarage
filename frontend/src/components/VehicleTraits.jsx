import { traitsForType, traitLabel, MAX_VEHICLE_TRAITS } from "@/lib/vehicleTraits";

// Read-only display of a vehicle's traits.
export function VehicleTraitChips({ traits, className = "", testid = "vehicle-trait-chips" }) {
  if (!traits || !traits.length) return null;
  return (
    <div className={`flex flex-wrap gap-1.5 ${className}`} data-testid={testid}>
      {traits.map((t) => (
        <span
          key={t}
          data-testid={`vehicle-trait-${t}`}
          className="rounded-full border-2 border-secondary/40 bg-secondary/10 px-2.5 py-0.5 font-fredoka text-[11px] font-semibold text-secondary"
        >
          {traitLabel(t)}
        </span>
      ))}
    </div>
  );
}

// Editable multi-select of traits for a vehicle type (capped at MAX_VEHICLE_TRAITS).
export function VehicleTraitSelector({ value = [], onChange, vehicleType, toy = false, max = MAX_VEHICLE_TRAITS }) {
  const options = traitsForType(vehicleType, toy);
  const toggle = (id) => {
    if (value.includes(id)) onChange(value.filter((x) => x !== id));
    else if (value.length < max) onChange([...value, id]);
  };
  return (
    <div className="flex flex-wrap gap-2" data-testid="vehicle-trait-selector">
      {options.map((t) => {
        const active = value.includes(t.id);
        return (
          <button
            key={t.id}
            type="button"
            data-testid={`vehicle-trait-toggle-${t.id}`}
            onClick={() => toggle(t.id)}
            aria-pressed={active}
            className={`rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors duration-150 ${
              active
                ? "border-secondary bg-secondary text-secondary-foreground"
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
