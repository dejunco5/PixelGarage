import { useCallback, useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import api from "@/lib/api";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import { LandmarkCard } from "@/components/LandmarksPanel";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import { useReactionStore } from "@/context/ReactionsContext";
import useMyLocation from "@/hooks/useMyLocation";
import { landmarkSections, landmarkParams } from "@/lib/landmarkFilters";

const PAGE = 24;

// Encyclopedia → Landmarks (REQ-346): every visible landmark, name search, category/country filters, A–Z or Nearest.
export default function LandmarkLibrary() {
  const { openLandmark } = useLandmarkDrawer();
  const { seedReactions } = useReactionStore();
  const { me, acquireLocation } = useMyLocation();
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [cats, setCats] = useState([]);
  const [countries, setCountries] = useState([]);
  const [sort, setSort] = useState("name");
  const [catCounts, setCatCounts] = useState({});
  const [countryOptions, setCountryOptions] = useState([]);
  const [items, setItems] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [more, setMore] = useState(false);
  const [error, setError] = useState(false);
  const seq = useRef(0);

  useEffect(() => {
    const t = setTimeout(() => setQ(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);
  useEffect(() => {
    api.get("/landmarks/counts").then(({ data }) => setCatCounts(data || {})).catch(() => {});
    api.get("/landmarks/countries", { params: { scope: "library" } }).then(({ data }) => setCountryOptions(data.countries || [])).catch(() => {});
  }, []);
  const onSort = async (val) => {
    if (val === "nearest" && !(await acquireLocation())) return;
    setSort(val);
  };
  const params = useCallback((skip) => ({ ...landmarkParams({ q, cats, countries, sort, me }), skip, limit: PAGE }), [q, cats, countries, sort, me]);
  const load = useCallback(() => {
    const s = ++seq.current;
    setItems(null);
    setError(false);
    api.get("/landmarks", { params: params(0) })
      .then(({ data }) => { if (s !== seq.current) return; seedReactions?.(data.items, "landmark"); setItems(data.items); setHasMore(data.has_more); })
      .catch(() => { if (s === seq.current) setError(true); });
  }, [params]); // eslint-disable-line react-hooks/exhaustive-deps -- seedReactions is stable
  useEffect(() => { load(); }, [load]);
  const loadMore = () => {
    setMore(true);
    api.get("/landmarks", { params: params(items.length) })
      .then(({ data }) => { seedReactions?.(data.items, "landmark"); setItems((x) => [...x, ...data.items]); setHasMore(data.has_more); })
      .finally(() => setMore(false));
  };

  const sections = landmarkSections({ prefix: "enc-lm", cats, setCats, catCounts, countries, setCountries, countryOptions,
    sort, onSort, sorts: ["name", "nearest"], defaultSort: "name" });
  return (
    <div data-testid="landmark-library">
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="w-full sm:w-64">
          <SearchBox value={search} onValueChange={setSearch} placeholder="Search landmark name…"
            inputTestid="landmark-library-search-input" clearTestid="landmark-library-search-clear" />
        </div>
        <FilterSortMenu testid="landmark-library-filter-sort" activeCount={cats.length + countries.length + (sort !== "name" ? 1 : 0)} sections={sections} />
      </div>
      <ActiveFilterChips sections={sections} testid="landmark-library-active-filters" />
      {error ? (
        <LoadError testid="landmark-library-load-error" what="landmarks" onRetry={load} />
      ) : items === null ? (
        <SkeletonFeedGrid count={6} />
      ) : !items.length ? (
        <EmptyState testid="landmark-library-empty" variant="filtered" title="No landmarks found" description="Try a different search or filter." />
      ) : (
        <>
          <div data-testid="landmark-library-grid" className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
            {items.map((lm) => <LandmarkCard key={lm.id} lm={lm} onOpen={(x) => openLandmark(x.id, { backLabel: "Back to Encyclopedia" })} />)}
          </div>
          {hasMore && (
            <div className="mt-8 flex justify-center">
              <button type="button" data-testid="landmark-library-load-more" onClick={loadMore} disabled={more} className="btn-ghost-cozy btn-md disabled:opacity-50">
                {more && <Loader2 className="icon-md animate-spin" />} Load more
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
