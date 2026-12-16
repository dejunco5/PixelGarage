import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, ToyBrick, Rocket, GitBranch, Tag, Shapes,
} from "lucide-react";
import { mediaUrl } from "@/lib/api";
import KindPills from "@/components/KindPills";
import { CardTitle, VehicleTitle, CardDetails, CardDetail, CardPills, InfoPill, TYPE_LINE_CLASS } from "@/components/InfoBlocks";

export const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Aircraft: Plane, Airplane: Plane, Helicopter: Plane, Train: TrainFront, Spacecraft: Rocket, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

export default function EncyclopediaCard({ entry }) {
  const TypeIcon = TYPE_ICONS[entry.vehicle_type] || Car;
  const grouped = entry.versions > 1;
  const kind = { is_toy: entry.variant === "toy", is_fictional: entry.variant === "fictional" || !!entry.is_fictional };
  const genTrim = grouped ? "" : [entry.generation, entry.trim].filter(Boolean).join(" · ");
  const to = grouped
    ? `/encyclopedia/model/${encodeURIComponent(entry.model_key)}`
    : `/encyclopedia/${encodeURIComponent(entry.key)}`;
  const [imageFailed, setImageFailed] = useState(false);
  const showImage = entry.image && !imageFailed;

  return (
    <Link
      to={to}
      data-testid={`encyclopedia-card-${grouped ? entry.model_key : entry.key}`}
      className="card-cozy group relative flex h-full flex-col overflow-hidden p-0 transition-transform duration-150 hover:-translate-y-1"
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

      <div className="flex flex-1 flex-col gap-2 p-3">
        <div className="min-w-0">
          <CardTitle><VehicleTitle make={entry.make} model={entry.model} /></CardTitle>
          <p className={`mt-0.5 flex items-center gap-1.5 ${TYPE_LINE_CLASS}`}><Shapes className="h-3.5 w-3.5 text-primary" /> {entry.vehicle_type}</p>
        </div>
        {!grouped && (entry.year_range || genTrim) && (
          <CardDetails>
            {entry.year_range && <CardDetail icon={GitBranch}>{entry.year_range}</CardDetail>}
            {genTrim && <CardDetail icon={entry.generation ? GitBranch : Tag}>{genTrim}</CardDetail>}
          </CardDetails>
        )}
        {(grouped || kind.is_toy || kind.is_fictional) && (
          <CardPills>
            <KindPills item={kind} size="sm" testid={`encyclopedia-card-kind-${grouped ? entry.model_key : entry.key}`} />
            {grouped && <InfoPill size="sm" tone="primary" icon={Layers} testid="encyclopedia-card-versions">{entry.versions} versions</InfoPill>}
          </CardPills>
        )}
        {entry.fun_fact && (
          <p className="line-clamp-2 font-nunito text-xs text-foreground/80">{entry.fun_fact}</p>
        )}
      </div>
    </Link>
  );
}
