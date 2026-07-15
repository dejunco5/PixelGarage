import { useState } from "react";
import { Trash2, MapPin } from "lucide-react";
import CardMediaToggle from "@/components/CardMediaToggle";

function GalleryCard({ item, onDelete }) {
  const hasSprite = Boolean(item.sprite_image);
  const [mode, setMode] = useState(hasSprite ? "sprite" : "photo");
  const src = mode === "sprite" && hasSprite ? item.sprite_image : item.original_image;
  const hasLoc = item.lat != null && item.lng != null;
  const obscured = item.location_precision === "obscured";

  return (
    <div
      data-testid={`gallery-card-${item.id}`}
      className="card-cozy group relative overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1"
    >
      <div className="relative aspect-video w-full overflow-hidden bg-muted">
        <img
          key={mode}
          src={src}
          alt={`${item.make} ${item.model}`}
          className="h-full w-full object-cover animate-in fade-in duration-300"
        />
        {hasLoc && (
          <span className="chip absolute bottom-2 right-2 !py-0.5 text-xs">
            <MapPin className="h-3 w-3" />
            {obscured ? "approx" : "located"}
          </span>
        )}
      </div>
      {hasSprite && (
        <div className="absolute left-2 top-2">
          <CardMediaToggle mode={mode} setMode={setMode} testid={`gallery-toggle-${item.id}`} />
        </div>
      )}
      <div className="flex flex-col gap-0.5 p-3">
        <p className="font-fredoka text-base font-semibold text-foreground">
          {item.make} <span className="text-primary">{item.model}</span>
        </p>
        <p className="font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
          {[item.vehicle_type, item.year, item.color].filter(Boolean).join(" · ") || "—"}
        </p>
      </div>
      <button
        data-testid={`delete-${item.id}`}
        onClick={() => onDelete(item.id)}
        title="Remove from garage"
        className="absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card/90 text-foreground backdrop-blur-sm transition-all duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
      >
        <Trash2 className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}

export default function Gallery({ items, onDelete }) {
  return (
    <div
      data-testid="gallery-grid"
      className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
    >
      {items.map((item) => (
        <GalleryCard key={item.id} item={item} onDelete={onDelete} />
      ))}
    </div>
  );
}
