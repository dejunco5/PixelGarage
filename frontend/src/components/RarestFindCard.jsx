import RarityBadge from "@/components/RarityBadge";
import { mediaUrl } from "@/lib/api";

const BLANK = ["none", "unknown", ""];

export default function RarestFindCard({ vehicle, className = "", testid = "rarest-find" }) {
  if (!vehicle || !vehicle.rarity) return null;
  const name = [vehicle.year, vehicle.make, vehicle.model]
    .filter((x) => x && !BLANK.includes(String(x).toLowerCase()))
    .join(" ");
  const img = mediaUrl(vehicle.sprite_image || vehicle.original_image);
  return (
    <div data-testid={testid} className={`card-cozy flex items-center gap-4 p-4 ${className}`}>
      <div className="h-20 w-20 shrink-0 overflow-hidden rounded-xl border-2 border-border bg-muted">
        {img && <img src={img} alt={name || "Rarest find"} className="h-full w-full object-cover" />}
      </div>
      <div className="min-w-0 flex-1">
        <p className="font-vt323 text-[13px] uppercase tracking-widest text-secondary">Rarest find</p>
        <p data-testid={`${testid}-name`} className="mt-0.5 truncate font-fredoka text-lg font-bold text-foreground">
          {name || "Mystery ride"}
        </p>
        <div className="mt-1.5">
          <RarityBadge rarity={vehicle.rarity} explain size="sm" testid={`${testid}-badge`} />
        </div>
        {vehicle.rarity.reason && (
          <p className="mt-1.5 font-nunito text-xs leading-snug text-muted-foreground">{vehicle.rarity.reason}</p>
        )}
      </div>
    </div>
  );
}
