import { useState } from "react";
import { ExternalLink, Newspaper, Layers } from "lucide-react";
import { formatWhen } from "@/lib/mapUtils";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";

const typeById = Object.fromEntries(VEHICLE_TYPES.map((t) => [t.id, t]));

export default function NewsCard({ article }) {
  const alsoCoveredBy = article.also_covered_by || [];
  const [imageFailed, setImageFailed] = useState(false);
  const TypeIcon = (typeById[article.vehicle_type] || {}).Icon || Newspaper;
  const showImage = article.image && !imageFailed;

  return (
    <a
      href={article.link}
      target="_blank"
      rel="noopener noreferrer"
      data-testid={`news-card-${article.id}`}
      className="group relative flex w-full items-start gap-3 overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card p-3 shadow-[4px_4px_0_0_hsl(var(--foreground)/0.1)] transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="relative h-16 w-16 shrink-0 overflow-hidden rounded-xl bg-muted">
        {showImage ? (
          <img
            src={article.image}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover"
            onError={() => setImageFailed(true)}
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-muted text-muted-foreground">
            <TypeIcon className="h-6 w-6" />
          </div>
        )}
      </div>

      <div className="min-w-0 flex-1 pr-6">
        <div className="flex items-center justify-between gap-2 font-vt323 text-[11px] uppercase tracking-[0.15em] text-muted-foreground">
          <span className="text-primary">{article.source}</span>
          {article.published_at && <span>{formatWhen(article.published_at)}</span>}
        </div>
        <h3 className="mt-1 line-clamp-2 font-fredoka text-sm font-bold leading-tight text-foreground">
          {article.title}
        </h3>
        {alsoCoveredBy.length > 0 && (
          <span
            data-testid={`news-card-also-covered-${article.id}`}
            title={`Also covered by ${alsoCoveredBy.map((s) => s.source).join(", ")}`}
            className="mt-1.5 inline-flex items-center gap-1 rounded-full border border-border bg-muted px-2 py-0.5 font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground"
          >
            <Layers className="h-3 w-3" /> +{alsoCoveredBy.length} source{alsoCoveredBy.length > 1 ? "s" : ""}
          </span>
        )}
      </div>

      <ExternalLink className="absolute right-3 top-3 h-3.5 w-3.5 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
    </a>
  );
}
