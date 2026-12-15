import { useState } from "react";
import { MapPin, Key, Lock, CarFront, Eye } from "lucide-react";
import CardMediaToggle from "@/components/CardMediaToggle";
import useFlipClass from "@/lib/useFlipClass";
import SpriteVignette from "@/components/SpriteVignette";
import SpotlightPills from "@/components/SpotlightPills";
import RarityBadge from "@/components/RarityBadge";
import ScannedTag from "@/components/ScannedTag";
import KindPills from "@/components/KindPills";
import { tierFromScore } from "@/lib/rarity";
import RelativeDate from "@/components/RelativeDate";
import { useSettings } from "@/context/SettingsContext";
import { mediaUrl } from "@/lib/api";
import { TypeLine } from "@/lib/kind";
import { CardTitle, CardDetails, CardDetail, CardPills, InfoPill, TYPE_LINE_CLASS } from "@/components/InfoBlocks";

// Vehicle card details lines (Garage + Community): "year · colour" and "Spotted (date)", like the info page.
export function VehicleCardDetails({ item, prefix }) {
  return (
    <CardDetails>
      <CardDetail icon={CarFront} testid={`${prefix}-year-${item.id}`}>
        {item.year || "Year unknown"}
        {item.color && <span className="text-muted-foreground"> · {item.color}</span>}
      </CardDetail>
      <CardDetail icon={Eye} testid={`${prefix}-date-${item.id}`}>
        Spotted{" "}
        <RelativeDate
          iso={item.spotted_at || item.created_at}
          testid={`${prefix}-date-rel-${item.id}`}
          className="text-secondary hover:text-foreground"
        />
        {item.place_name && (
          <span data-testid={`${prefix}-place-${item.id}`}>
            {" · "}{item.location_precision === "obscured" ? "near " : ""}{item.place_name}
          </span>
        )}
      </CardDetail>
    </CardDetails>
  );
}

function GalleryCard({ item, onOpen, hint = false, spotlight }) {
  const { settings } = useSettings();
  const hasSprite = Boolean(item.sprite_image);
  const [mode, setMode] = useState(
    hasSprite && settings.defaultMedia === "sprite" ? "sprite" : "photo"
  );
  const [tilt, setTilt] = useState(hint);
  const src = mediaUrl(mode === "sprite" && hasSprite ? item.sprite_image : item.original_image);
  const flipCls = useFlipClass(mode);
  const hasLoc = item.lat != null && item.lng != null;
  const obscured = item.location_precision === "obscured";
  const isPrivate = item.visibility === "private" || item.visibility === "unlisted";
  const rarity = item.rarity_score != null ? {
    tier: tierFromScore(item.rarity_score), score: item.rarity_score, reason: item.rarity_reason || null,
    kind: item.is_toy ? "toy" : item.is_fictional ? "fictional" : "",
  } : spotlight?.rarity || null;
  return (
    <div
      data-testid={`gallery-card-${item.id}`}
      role="button"
      tabIndex={0}
      onClick={(e) => {
        setTilt(false);
        if (onOpen) onOpen(item, e.currentTarget.getBoundingClientRect());
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setTilt(false);
          if (onOpen) onOpen(item, e.currentTarget.getBoundingClientRect());
        }
      }}
      className={`card-cozy group relative flex h-full cursor-pointer flex-col overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1 ${
        tilt ? "animate-hint-tilt-flat" : ""
      }`}
    >
      <div className="relative aspect-video w-full overflow-hidden bg-muted">
        <img
          key={mode}
          src={src}
          alt={`${item.make} ${item.model}`}
          className={`h-full w-full object-cover ${flipCls}`}
        />
        {mode === "sprite" && hasSprite && <SpriteVignette testid={`gallery-vignette-${item.id}`} />}
      </div>
      {hasSprite && (
        <div className="absolute left-2 top-2">
          <CardMediaToggle mode={mode} setMode={setMode} testid={`gallery-toggle-${item.id}`} />
        </div>
      )}
      <div className="flex flex-1 flex-col gap-2 p-3">
        <div className="min-w-0">
          <CardTitle>{item.make} <span className="text-primary">{item.model}</span></CardTitle>
          <p className={`mt-0.5 ${TYPE_LINE_CLASS}`}><TypeLine item={item} /></p>
        </div>
        <VehicleCardDetails item={item} prefix="gallery" />
        {(rarity || item.is_toy || item.is_fictional || item.owned || isPrivate || (hasLoc && !item.place_name) || spotlight?.rarest || spotlight?.top_liked
          || (item.scanned !== false && item.vehicle_type && item.vehicle_type !== "None")) && (
        <CardPills testid={`gallery-pills-${item.id}`}>
          {rarity && <RarityBadge rarity={rarity} size="sm" testid={`gallery-rarity-${item.id}`} />}
          <KindPills item={item} size="sm" testid={`gallery-kind-${item.id}`} />
          {(spotlight?.rarest || spotlight?.top_liked) && (
            <SpotlightPills
              rarest={spotlight.rarest}
              topLiked={spotlight.rarest ? false : spotlight.top_liked}
              rarestCount={spotlight.rarest_count}
              lovedRank={spotlight.loved_rank}
              vehicleId={item.id}
              testidPrefix={`gallery-${item.id}`}
            />
          )}
          {item.owned && <InfoPill testid={`owned-chip-${item.id}`} tone="primary" size="sm" icon={Key}>Owned</InfoPill>}
          {isPrivate && <InfoPill testid={`gallery-private-${item.id}`} size="sm" icon={Lock}>Private</InfoPill>}
          <ScannedTag item={item} size="sm" testid={`gallery-scanned-${item.id}`} />
          {hasLoc && !item.place_name && <InfoPill testid={`gallery-located-${item.id}`} size="sm" icon={MapPin}>{obscured ? "Approx" : "Located"}</InfoPill>}
        </CardPills>
        )}
      </div>
    </div>
  );
}

export default function Gallery({ items, onOpen, hintFirst = false, spotlight = {} }) {
  return (
    <div
      data-testid="gallery-grid"
      className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children"
    >
      {items.map((item, i) => (
        <GalleryCard
          key={item.id}
          item={item}
          onOpen={onOpen}
          hint={hintFirst && i === 0}
          spotlight={spotlight[item.id]}
        />
      ))}
    </div>
  );
}
