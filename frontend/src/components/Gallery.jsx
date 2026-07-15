import { useState } from "react";
import { Trash2 } from "lucide-react";

function GalleryCard({ item, onDelete }) {
  const [hover, setHover] = useState(false);
  const showSprite = hover && item.sprite_image;

  return (
    <div
      data-testid={`gallery-card-${item.id}`}
      className="card-cozy group relative overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1"
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
    >
      <div className="aspect-[4/3] w-full overflow-hidden bg-muted">
        <img
          src={showSprite ? item.sprite_image : item.original_image}
          alt={`${item.make} ${item.model}`}
          className="h-full w-full object-cover"
        />
      </div>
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
        className="absolute right-2 top-2 flex h-8 w-8 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground opacity-0 transition-all duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2 group-hover:opacity-100"
      >
        <Trash2 className="h-3.5 w-3.5" />
      </button>
      {item.sprite_image && (
        <span className="chip absolute left-2 top-2 !py-0.5 text-xs">hover</span>
      )}
    </div>
  );
}

export default function Gallery({ items, onDelete }) {
  return (
    <div
      data-testid="gallery-grid"
      className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
    >
      {items.map((item) => (
        <GalleryCard key={item.id} item={item} onDelete={onDelete} />
      ))}
    </div>
  );
}
