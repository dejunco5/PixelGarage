import { useState, useEffect, useCallback, useMemo } from "react";
import api from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import NewsCard from "@/components/NewsCard";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";

const typeById = Object.fromEntries(VEHICLE_TYPES.map((t) => [t.id, t]));

// Matches NewsCard's compact thumbnail-row shape (not the shared
// SkeletonFeedGrid, which is sized for Community's tall flip cards).
function SkeletonNewsGrid({ count = 6 }) {
  return (
    <div data-testid="skeleton-news-grid" className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3" role="status" aria-label="Loading">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="flex items-start gap-3 rounded-2xl border-2 border-border bg-card p-3">
          <Skeleton className="h-16 w-16 shrink-0 rounded-xl" />
          <div className="min-w-0 flex-1">
            <Skeleton className="mb-2 h-3 w-1/3" />
            <Skeleton className="mb-1.5 h-4 w-full" />
            <Skeleton className="h-4 w-2/3" />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function NewsPanel() {
  const [articles, setArticles] = useState(null);
  const [typeFilter, setTypeFilter] = useState("all");

  const load = useCallback(async () => {
    setArticles(null);
    try {
      const { data } = await api.get("/news");
      setArticles(data.articles || []);
    } catch {
      setArticles([]);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  // Only offer filter pills for types actually present, so a single-type feed
  // (as of today, everything is "Car") doesn't show empty/dead filter options.
  const presentTypes = useMemo(() => {
    const ids = new Set((articles || []).map((a) => a.vehicle_type).filter(Boolean));
    return VEHICLE_TYPES.filter((t) => ids.has(t.id));
  }, [articles]);

  const visibleArticles = useMemo(() => {
    if (!articles) return null;
    if (typeFilter === "all") return articles;
    return articles.filter((a) => a.vehicle_type === typeFilter);
  }, [articles, typeFilter]);

  return (
    <div data-testid="news-panel">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-fredoka text-xl font-bold text-foreground">Vehicle news</h2>
        {presentTypes.length > 1 && (
          <div data-testid="news-type-filter" className="inline-flex flex-wrap gap-1 rounded-2xl border-2 border-border bg-card p-1">
            <button
              data-testid="news-type-filter-all"
              onClick={() => setTypeFilter("all")}
              className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors duration-150 ${
                typeFilter === "all" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
              }`}
            >
              All
            </button>
            {presentTypes.map((t) => (
              <button
                key={t.id}
                data-testid={`news-type-filter-${t.id}`}
                onClick={() => setTypeFilter(t.id)}
                className={`flex items-center gap-1.5 rounded-xl px-3 py-1.5 font-fredoka text-xs font-semibold transition-colors duration-150 ${
                  typeFilter === t.id ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <t.Icon className="h-3.5 w-3.5" /> {t.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {visibleArticles === null ? (
        <SkeletonNewsGrid count={6} />
      ) : visibleArticles.length === 0 ? (
        <EmptyState
          testid="news-empty"
          title="No news right now"
          description={typeFilter === "all" ? "Check back soon." : `No ${(typeById[typeFilter] || {}).label || typeFilter} news right now.`}
        />
      ) : (
        <div data-testid="news-grid" className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
          {visibleArticles.map((article) => (
            <NewsCard key={article.id} article={article} />
          ))}
        </div>
      )}
    </div>
  );
}
