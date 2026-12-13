import { useState } from "react";
import { Trash2, MapPin, Key, Lock } from "lucide-react";
import CardMediaToggle from "@/components/CardMediaToggle";
import useFlipClass from "@/lib/useFlipClass";
import SpriteVignette from "@/components/SpriteVignette";
import SpotlightPills from "@/components/SpotlightPills";
import RarityBadge from "@/components/RarityBadge";
import ScannedTag from "@/components/ScannedTag";
import KindPills from "@/components/KindPills";
import ArtStyleTag from "@/components/ArtStyleTag";
import { tierFromScore } from "@/lib/rarity";
import RelativeDate from "@/components/RelativeDate";
import { useSettings } from "@/context/SettingsContext";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { mediaUrl } from "@/lib/api";
import { typeLine } from "@/lib/kind";

function GalleryCard({ item, onDelete, onOpen, hint = false, spotlight }) {
  const { settings } = useSettings();
  const { user } = useAuth();
  const confirm = useConfirm();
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
      className={`card-cozy group relative cursor-pointer overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1 ${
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
      <div className="flex flex-col gap-2 p-3">
        <div className="flex min-w-0 flex-col gap-0.5">
          <p className="font-fredoka text-base font-semibold text-foreground">
            {item.make} <span className="text-primary">{item.model}</span>
          </p>
          <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">{typeLine(item) || "—"}</p>
        </div>
        {(rarity || item.art_style || item.is_toy || item.is_fictional || item.owned || isPrivate || spotlight?.rarest || spotlight?.top_liked) && (
          <div className="flex flex-wrap items-center gap-1.5" data-testid={`gallery-pills-${item.id}`}>
            {rarity && <RarityBadge rarity={rarity} size="sm" testid={`gallery-rarity-${item.id}`} />}
            <KindPills item={item} testid={`gallery-kind-${item.id}`} />
            <ArtStyleTag item={item} testid={`gallery-style-${item.id}`} />
            {item.owned && (
              <span data-testid={`owned-chip-${item.id}`}
                className="flex shrink-0 items-center gap-1 rounded-full border-2 border-primary/50 bg-primary px-2 py-0.5 font-fredoka text-[10px] font-bold uppercase tracking-wide text-primary-foreground">
                <Key className="h-3 w-3" /> Owned
              </span>
            )}
            {isPrivate && (
              <span data-testid={`gallery-private-${item.id}`} className="chip !py-0.5 text-xs"><Lock className="h-3 w-3" /> Private</span>
            )}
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
          </div>
        )}
        <div data-testid={`gallery-date-${item.id}`}
          className="mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
          <RelativeDate
            iso={item.spotted_at || item.created_at}
            testid={`gallery-date-rel-${item.id}`}
            className="font-vt323 text-[12px] uppercase tracking-wider text-muted-foreground hover:text-foreground"
          />
          <span className="flex min-w-0 items-center gap-1.5">
            <ScannedTag item={item} testid={`gallery-scanned-${item.id}`} />
            {hasLoc && (
              <span className="chip !py-0.5 text-xs" data-testid={`gallery-located-${item.id}`}>
                <MapPin className="h-3 w-3" /> {obscured ? "Approx" : "Located"}
              </span>
            )}
          </span>
        </div>
      </div>
      <button
        data-testid={`delete-${item.id}`}
        onClick={async (e) => {
          e.stopPropagation();
          const ok = await confirm({
            title: "Remove this vehicle?",
            description: `${item.make} ${item.model} will be removed from your garage. This can't be undone.`,
            confirmText: "Remove",
          });
          if (ok) onDelete(item.id);
        }}
        title="Remove from garage"
        className={`absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card/90 text-foreground backdrop-blur-sm transition-all duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2 ${
          user?.is_guest ? "hidden" : ""
        }`}
      >
        <Trash2 className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}

export default function Gallery({ items, onDelete, onOpen, hintFirst = false, spotlight = {} }) {
  return (
    <div
      data-testid="gallery-grid"
      className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children"
    >
      {items.map((item, i) => (
        <GalleryCard
          key={item.id}
          item={item}
          onDelete={onDelete}
          onOpen={onOpen}
          hint={hintFirst && i === 0}
          spotlight={spotlight[item.id]}
        />
      ))}
    </div>
  );
}
