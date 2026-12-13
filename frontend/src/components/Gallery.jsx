import { useState, useEffect } from "react";
import { Trash2, MapPin, Key } from "lucide-react";
import CardMediaToggle from "@/components/CardMediaToggle";
import useFlipClass from "@/lib/useFlipClass";
import SpriteVignette from "@/components/SpriteVignette";
import SpotlightPills from "@/components/SpotlightPills";
import RarityBadge from "@/components/RarityBadge";
import ScannedTag from "@/components/ScannedTag";
import ArtStyleTag from "@/components/ArtStyleTag";
import { formatColorLivery, formatTrim, placeLabelFromAddress } from "@/lib/mapUtils";
import RelativeDate from "@/components/RelativeDate";
import { useSettings } from "@/context/SettingsContext";
import { useAuth } from "@/context/AuthContext";
import { useConfirm } from "@/context/ConfirmContext";
import { API, mediaUrl } from "@/lib/api";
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
  const colorLivery = formatColorLivery(item);
  const trimText = formatTrim(item);
  const obscured = item.location_precision === "obscured";
  const [place, setPlace] = useState(null);

  useEffect(() => {
    if (!hasLoc || place) return;
    let cancelled = false;
    fetch(`${API}/geo/reverse?lat=${item.lat}&lng=${item.lng}`)
      .then((r) => r.json())
      .then((d) => {
        if (cancelled) return;
        const name = placeLabelFromAddress(d.address);
        if (name) setPlace(name);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [hasLoc, place, item.lat, item.lng]);

  const locationText =
    place ||
    (hasLoc ? `${obscured ? "≈ " : ""}${item.lat.toFixed(3)}, ${item.lng.toFixed(3)}` : "");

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
        <ScannedTag item={item} className="absolute bottom-2 left-2" testid={`gallery-scanned-${item.id}`} />
        {spotlight?.rarity && (
          <div className="absolute bottom-2 right-2">
            <RarityBadge rarity={spotlight.rarity} testid={`gallery-rarity-${item.id}`} />
          </div>
        )}
      </div>
      {hasSprite && (
        <div className="absolute left-2 top-2">
          <CardMediaToggle mode={mode} setMode={setMode} testid={`gallery-toggle-${item.id}`} />
        </div>
      )}
      <div className="flex items-start justify-between gap-2 p-3 pb-12">
        <div className="flex min-w-0 flex-col gap-0.5">
          <p className="font-fredoka text-base font-semibold text-foreground">
            {item.make} <span className="text-primary">{item.model}</span>
          </p>
          <p className="font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
            {[typeLine(item), (item.visibility === "private" || item.visibility === "unlisted") && "Private"].filter(Boolean).join(" · ") || "—"}
            {colorLivery && (
              <span data-testid={`gallery-color-${item.id}`} className="text-secondary"> · {colorLivery}</span>
            )}
            {trimText && (
              <span data-testid={`gallery-trim-${item.id}`} className="text-secondary"> · {trimText}</span>
            )}
          </p>
          <ArtStyleTag item={item} className="mt-1" testid={`gallery-style-${item.id}`} />
        </div>
        {item.owned && (
          <span
            data-testid={`owned-chip-${item.id}`}
            className="flex shrink-0 items-center gap-1 rounded-full border-2 border-primary/50 bg-primary px-2 py-0.5 font-fredoka text-[10px] font-bold uppercase tracking-wide text-primary-foreground"
          >
            <Key className="h-3 w-3" /> Owned
          </span>
        )}
      </div>
      <div className="absolute inset-x-3 bottom-2 flex items-end justify-between gap-2">
        {spotlight && (spotlight.rarest || spotlight.top_liked) ? (
          <SpotlightPills
            rarest={spotlight.rarest}
            topLiked={spotlight.top_liked}
            rarestCount={spotlight.rarest_count}
            lovedRank={spotlight.loved_rank}
            vehicleId={item.id}
            testidPrefix={`gallery-${item.id}`}
          />
        ) : (
          <span />
        )}
        <div
          data-testid={`gallery-date-${item.id}`}
          className="flex flex-col items-end gap-0.5 text-right"
        >
          <RelativeDate
            iso={item.spotted_at || item.created_at}
            testid={`gallery-date-rel-${item.id}`}
            className="font-vt323 text-[11px] uppercase tracking-wider text-muted-foreground hover:text-foreground"
          />
          {hasLoc && (
            <span className="flex items-center gap-1 font-vt323 text-[11px] uppercase tracking-wider text-secondary">
              <MapPin className="h-3 w-3 shrink-0" />
              {locationText}
            </span>
          )}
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
