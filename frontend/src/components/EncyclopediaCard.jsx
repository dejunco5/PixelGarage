import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, ToyBrick,
  Rocket,
} from "lucide-react";
import { mediaUrl } from "@/lib/api";

export const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Aircraft: Plane, Airplane: Plane, Helicopter: Plane, Train: TrainFront, Spacecraft: Rocket, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

export default function EncyclopediaCard({ entry }) {
  const TypeIcon = TYPE_ICONS[entry.vehicle_type] || Car;
  const grouped = entry.versions > 1;
  const variant = { toy: "Toy", fictional: "Fictional" }[entry.variant] || "";
  const subtitle = grouped ? null : [variant, entry.generation, entry.trim, entry.year_range].filter(Boolean).join(" · ");
  const to = grouped
    ? `/encyclopedia/model/${encodeURIComponent(entry.model_key)}`
    : `/encyclopedia/${encodeURIComponent(entry.key)}`;
  const [imageFailed, setImageFailed] = useState(false);
  const showImage = entry.image && !imageFailed;

  return (
    <Link
      to={to}
      data-testid={`encyclopedia-card-${grouped ? entry.model_key : entry.key}`}
      className="group relative flex flex-col overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card shadow-[4px_4px_0_0_hsl(var(--foreground)/0.1)] transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="relative aspect-video w-full overflow-hidden bg-muted">
        {showImage ? (
          <img
            src={mediaUrl(entry.image)}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover"
            onError={() => setImageFailed(true)}
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-primary/10 via-muted to-muted">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/15 text-primary">
              <TypeIcon className="h-7 w-7" />
            </span>
          </div>
        )}
      </div>

      <div className="p-3">
        <div className="flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-[0.15em] text-primary">
          <TypeIcon className="h-3.5 w-3.5" /> {entry.vehicle_type}
        </div>
        <h3 className="mt-1 font-fredoka text-base font-bold leading-tight text-foreground">
          {entry.make} <span className="text-primary">{entry.model}</span>
        </h3>
        {grouped ? (
          <span data-testid="encyclopedia-card-versions" className="mt-1 inline-flex items-center gap-1 rounded-full bg-primary/15 px-2 py-0.5 font-nunito text-[11px] font-semibold text-primary">
            <Layers className="h-3 w-3" /> {entry.versions} versions
          </span>
        ) : subtitle && (
          <p className="mt-0.5 truncate font-nunito text-xs text-muted-foreground">{subtitle}</p>
        )}
        {entry.fun_fact && (
          <p className="mt-1.5 line-clamp-2 font-nunito text-xs text-foreground/80">{entry.fun_fact}</p>
        )}
      </div>
    </Link>
  );
}
