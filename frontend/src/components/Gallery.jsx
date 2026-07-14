import { useState } from "react";
import { Trash2, History } from "lucide-react";

function GalleryCard({ item, span, onDelete }) {
  const [hover, setHover] = useState(false);
  const showSprite = hover && item.sprite_image;

  return (
    <div
      data-testid={`gallery-card-${item.id}`}
      className={`group relative overflow-hidden border border-cyan-400/20 bg-[#0b0c10] ${span}`}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
    >
      <img
        src={showSprite ? item.sprite_image : item.original_image}
        alt={`${item.make} ${item.model}`}
        className="h-full min-h-[160px] w-full object-cover transition-[filter] duration-150"
        style={{ filter: showSprite ? "none" : "grayscale(0.5) brightness(0.75)" }}
      />
      <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black via-black/70 to-transparent p-3">
        <p className="font-display text-sm font-bold tracking-tight text-white">
          {item.make} <span className="text-cyan-400">{item.model}</span>
        </p>
        <p className="font-mono text-[10px] uppercase tracking-widest text-[#A0AAB2]">
          {[item.year, item.color].filter(Boolean).join(" · ") || "—"}
        </p>
      </div>
      <button
        data-testid={`delete-${item.id}`}
        onClick={() => onDelete(item.id)}
        className="absolute right-2 top-2 border border-[#ff00ff] bg-black/70 p-1.5 text-white opacity-0 transition-opacity duration-150 hover:bg-[#ff00ff] hover:text-black group-hover:opacity-100"
      >
        <Trash2 className="h-3.5 w-3.5" />
      </button>
      {item.sprite_image && (
        <span className="absolute left-2 top-2 border border-cyan-400/50 bg-black/70 px-2 py-0.5 font-mono text-[9px] uppercase tracking-widest text-cyan-400">
          hover
        </span>
      )}
    </div>
  );
}

const SPANS = [
  "md:col-span-5 lg:col-span-7",
  "md:col-span-3 lg:col-span-5",
  "md:col-span-4 lg:col-span-4",
  "md:col-span-4 lg:col-span-4",
  "md:col-span-4 lg:col-span-4",
];

export default function Gallery({ items, onDelete }) {
  if (!items || items.length === 0) return null;

  return (
    <section data-testid="gallery" className="mt-20">
      <div className="mb-6 flex items-center gap-3">
        <History className="h-5 w-5 text-cyan-400" />
        <h2 className="font-display text-2xl font-bold tracking-tight sm:text-3xl">
          GARAGE HISTORY
        </h2>
        <span className="font-mono text-xs text-[#4A5568]">
          [{items.length}]
        </span>
      </div>

      <div className="grid auto-rows-[180px] grid-cols-1 gap-4 md:grid-cols-8 lg:grid-cols-12">
        {items.map((item, i) => (
          <GalleryCard
            key={item.id}
            item={item}
            span={SPANS[i % SPANS.length]}
            onDelete={onDelete}
          />
        ))}
      </div>
    </section>
  );
}
