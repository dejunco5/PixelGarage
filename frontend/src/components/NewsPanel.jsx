import { useState, useEffect, useCallback, useMemo } from "react";
import api from "@/lib/api";
import { Skeleton } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import NewsCard from "@/components/NewsCard";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import { VEHICLE_TYPES } from "@/lib/vehicleTypes";

const NEWS_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
];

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
  const [typeFilter, setTypeFilter] = useState([]);
  const [sourceFilter, setSourceFilter] = useState([]);
  const [sort, setSort] = useState("newest");
  const [search, setSearch] = useState("");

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

  // Sources are scoped to the selected vehicle type(s), so choosing types narrows
  // the Source list to only outlets that actually cover those types.
  const presentSources = useMemo(() => {
    const scoped = (articles || []).filter(
      (a) => typeFilter.length === 0 || typeFilter.includes(a.vehicle_type)
    );
    const set = new Set(scoped.map((a) => a.source).filter(Boolean));
    return [...set].sort((a, b) => a.localeCompare(b));
  }, [articles, typeFilter]);

  // Drop any selected sources that aren't valid for the current type(s) so the
  // Source filter never hides every article.
  useEffect(() => {
    setSourceFilter((cur) => {
      const kept = cur.filter((s) => presentSources.includes(s));
      return kept.length === cur.length ? cur : kept;
    });
  }, [presentSources]);

  const visibleArticles = useMemo(() => {
    if (!articles) return null;
    const q = search.trim().toLowerCase();
    const list = articles.filter((a) => {
      if (typeFilter.length > 0 && !typeFilter.includes(a.vehicle_type)) return false;
      if (sourceFilter.length > 0 && !sourceFilter.includes(a.source)) return false;
      if (q && !`${a.title || ""} ${a.source || ""}`.toLowerCase().includes(q)) return false;
      return true;
    });
    return [...list].sort((a, b) => {
      const da = new Date(a.published_at || 0).getTime();
      const db = new Date(b.published_at || 0).getTime();
      return sort === "oldest" ? da - db : db - da;
    });
  }, [articles, typeFilter, sourceFilter, search, sort]);

  const newsSections = [
    ...(presentTypes.length > 0
      ? [{
          key: "type",
          label: "Vehicle type",
          multi: true,
          value: typeFilter,
          onChange: setTypeFilter,
          defaultId: "all",
          options: [
            { id: "all", label: "All" },
            ...presentTypes.map((t) => ({ id: t.id, label: t.label, Icon: t.Icon })),
          ],
        }]
      : []),
    ...(presentSources.length > 1
      ? [{
          key: "source",
          label: "Source",
          multi: true,
          value: sourceFilter,
          onChange: setSourceFilter,
          defaultId: "all",
          options: [
            { id: "all", label: "All" },
            ...presentSources.map((s) => ({ id: s, label: s })),
          ],
        }]
      : []),
    { key: "sort", label: "Sort", value: sort, onChange: setSort, defaultId: "newest", options: NEWS_SORTS },
  ];

  const activeCount = typeFilter.length + sourceFilter.length;
  const searching = search.trim().length > 0;

  return (
    <div data-testid="news-panel">
      <div className="mb-4 flex items-center gap-2">
        <h2 className="font-fredoka text-xl font-bold text-foreground">Vehicle news</h2>
      </div>

      <div className="mb-4 flex w-full flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <FilterSortMenu testid="news-filter-sort" activeCount={activeCount} sections={newsSections} />
        </div>
        <div className="w-full">
          <SearchBox
            value={search}
            onValueChange={setSearch}
            placeholder="Search headlines…"
            inputTestid="news-search-input"
            clearTestid="news-search-clear"
          />
        </div>
      </div>

      <ActiveFilterChips sections={newsSections} testid="news-active-filters" />

      {visibleArticles === null ? (
        <SkeletonNewsGrid count={6} />
      ) : visibleArticles.length === 0 ? (
        <EmptyState
          testid="news-empty"
          variant={searching || activeCount > 0 ? "filtered" : undefined}
          title={searching || activeCount > 0 ? "No matching news" : "No news right now"}
          description={
            searching
              ? `No headlines match “${search.trim()}”.`
              : activeCount > 0
              ? "No news matches these filters right now."
              : "Check back soon."
          }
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
