import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Car, Bike, Truck, Bus, Plane, Ship, Tractor, TrainFront, Caravan, Layers, Zap, Forklift, Mountain, ToyBrick, Rocket, GitBranch, Tag, Shapes,
} from "lucide-react";
import { mediaUrl } from "@/lib/api";
import KindPills from "@/components/KindPills";
import { CardTitle, VehicleTitle, CardDetails, CardDetail, CardPills, InfoPill } from "@/components/InfoBlocks";

export const TYPE_ICONS = {
  Car, Motorcycle: Bike, Scooter: Zap, Bicycle: Bike, Truck, Bus, Van: Caravan,
  Aircraft: Plane, Airplane: Plane, Helicopter: Plane, Train: TrainFront, Spacecraft: Rocket, Boat: Ship, Tractor,
  Utility: Forklift, Recreation: Mountain, Diecast: ToyBrick, Other: Layers,
};

export default function EncyclopediaCard({ entry }) {
  const TypeIcon = TYPE_ICONS[entry.vehicle_type] || Car;
  const grouped = entry.versions > 1;
  const kind = { is_toy: entry.variant === "toy", is_fictional: entry.variant === "fictional" || !!entry.is_fictional };
  const cardId = grouped ? entry.model_key : entry.key;
  // Single-version cards: "G-model · 1974–1989" (either part alone when only one exists).
  const genYears = [entry.generation, String(entry.year_range || "").replace(/\s*[-–]\s*/, "–")].filter(Boolean).join(" · ");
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
        <CardTitle><VehicleTitle make={entry.make} model={entry.model} /></CardTitle>
        <CardDetails>
          {entry.vehicle_type && <CardDetail icon={Shapes} testid={`encyclopedia-card-type-${cardId}`}>{entry.vehicle_type}</CardDetail>}
          {!grouped && genYears && <CardDetail icon={GitBranch}>{genYears}</CardDetail>}
          {!grouped && entry.trim && <CardDetail icon={Tag}>{entry.trim}</CardDetail>}
        </CardDetails>
        {(grouped || kind.is_toy || kind.is_fictional) && (
          <CardPills>
            {grouped && <InfoPill size="sm" tone="primary" icon={Layers} testid="encyclopedia-card-versions">{entry.versions} versions</InfoPill>}
            <KindPills item={kind} size="sm" testid={`encyclopedia-card-kind-${cardId}`} />
          </CardPills>
        )}
      </div>
    </Link>
  );
}
