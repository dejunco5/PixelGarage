import { useState, useEffect, useCallback } from "react";
import { Loader2, Car, Landmark } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import api from "@/lib/api";
import SearchBox from "@/components/SearchBox";
import FilterSortMenu from "@/components/FilterSortMenu";
import ActiveFilterChips from "@/components/ActiveFilterChips";
import EncyclopediaCard, { TYPE_ICONS } from "@/components/EncyclopediaCard";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import { bodySections } from "@/lib/bodyFilter";
import LoadError from "@/components/LoadError";
import CategoryToggle from "@/components/CategoryToggle";
import LandmarkLibrary from "@/components/LandmarkLibrary";

const PAGE = 30;

function VehicleEncyclopedia() {
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [filterType, setFilterType] = useState([]);
  const [filterMake, setFilterMake] = useState([]);
  const [filterBody, setFilterBody] = useState([]);
  const [bodyCounts, setBodyCounts] = useState({});
  const [sortBy, setSortBy] = useState("name");
  const [items, setItems] = useState(null);
  const [typeCounts, setTypeCounts] = useState({});
  const [makeCounts, setMakeCounts] = useState({});
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    setItems(null);
    setLoadError(false);
    try {
      const params = new URLSearchParams({
        q: debouncedSearch, type: filterType.join(","), make: filterMake.join(","), body: filterBody.join(","), sort: sortBy, skip: "0", limit: String(PAGE),
      });
      const { data } = await api.get(`/encyclopedia?${params.toString()}`);
      setItems(data);
      setHasMore(data.length === PAGE);
    } catch {
      setLoadError(true);
      setItems([]);
      setHasMore(false);
    }
  }, [debouncedSearch, filterType, filterMake, filterBody, sortBy]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    // Facet counts: type-counts reflects the selected make(s) and vice-versa.
    const typeParams = new URLSearchParams({ q: debouncedSearch });
    if (filterMake.length) typeParams.set("make", filterMake.join(","));
    const makeParams = new URLSearchParams({ q: debouncedSearch });
    if (filterType.length) makeParams.set("type", filterType.join(","));
    api.get(`/encyclopedia/type-counts?${typeParams.toString()}`)
      .then(({ data }) => { setTypeCounts(data.counts || {}); setTotal(data.total || 0); })
      .catch(() => { setTypeCounts({}); setTotal(0); });
    api.get(`/encyclopedia/make-counts?${makeParams.toString()}`)
      .then(({ data }) => setMakeCounts(data.counts || {}))
      .catch(() => setMakeCounts({}));
    const bodyParams = new URLSearchParams({ q: debouncedSearch, type: filterType.join(","), make: filterMake.join(",") });
    api.get(`/encyclopedia/body-counts?${bodyParams.toString()}`)
      .then(({ data }) => setBodyCounts(data.counts || {}))
      .catch(() => setBodyCounts({}));
  }, [debouncedSearch, filterType, filterMake]);

  const loadMore = async () => {
    if (!items) return;
    setLoadingMore(true);
    try {
      const params = new URLSearchParams({
        q: debouncedSearch, type: filterType.join(","), make: filterMake.join(","), body: filterBody.join(","), sort: sortBy,
        skip: String(items.length), limit: String(PAGE),
      });
      const { data } = await api.get(`/encyclopedia?${params.toString()}`);
      setItems((prev) => [...(prev || []), ...data]);
      setHasMore(data.length === PAGE);
    } catch {
      setHasMore(false);
    } finally {
      setLoadingMore(false);
    }
  };

  const typeEntries = Object.entries(typeCounts).sort((a, b) => b[1] - a[1]);
  const makeEntries = Object.entries(makeCounts).sort((a, b) => b[1] - a[1]);

  const sections = [
    {
      key: "type", label: "Vehicle type", multi: true, value: filterType, onChange: setFilterType, defaultId: "all",
      options: [{ id: "all", label: "All", count: total }, ...typeEntries.map(([t, c]) => ({ id: t, label: t, count: c, Icon: TYPE_ICONS[t] || Car }))],
    },
    {
      key: "make", label: "Make", multi: true, value: filterMake, onChange: setFilterMake, defaultId: "all",
      options: [{ id: "all", label: "All" }, ...makeEntries.map(([m, c]) => ({ id: m, label: m, count: c }))],
    },
    ...bodySections({ value: filterBody, onChange: setFilterBody, counts: bodyCounts }),
    {
      key: "sort", label: "Sort", value: sortBy, onChange: setSortBy, defaultId: "name",
      options: [{ id: "name", label: "Name A–Z" }, { id: "newest", label: "Newest added" }],
    },
  ];

  return (
    <div data-testid="encyclopedia-vehicles">
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="w-full sm:w-64">
          <SearchBox
            value={search}
            onValueChange={setSearch}
            suggestUrl="/encyclopedia/suggest"
            placeholder="Search make or model…"
            inputTestid="encyclopedia-search-input"
            clearTestid="encyclopedia-search-clear"
          />
        </div>
        <FilterSortMenu
          testid="encyclopedia-filter-sort"
          activeCount={filterType.length + filterMake.length + filterBody.length}
          sections={sections}
        />
      </div>

      <ActiveFilterChips sections={sections} testid="encyclopedia-active-filters" />

      {loadError ? (
        <LoadError testid="encyclopedia-load-error" what="the encyclopedia" onRetry={load} />
      ) : items === null ? (
        <SkeletonFeedGrid count={9} />
      ) : items.length === 0 ? (
        <EmptyState
          testid="encyclopedia-empty"
          title="No vehicles found yet"
          description={debouncedSearch || filterType.length > 0 || filterMake.length > 0 || filterBody.length > 0
            ? "Try a different search or filter."
            : "As drivers spot cars, their encyclopedia entries will show up here."}
        />
      ) : (
        <>
          <div data-testid="encyclopedia-grid" className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 stagger-children">
            {items.map((entry) => (
              <EncyclopediaCard key={entry.key} entry={entry} />
            ))}
          </div>
          {hasMore && (
            <div className="mt-6 flex justify-center">
              <button
                data-testid="encyclopedia-load-more"
                onClick={loadMore}
                disabled={loadingMore}
                className="btn-ghost-cozy btn-md disabled:opacity-60"
              >
                {loadingMore && <Loader2 className="icon-md animate-spin" />}
                Load more
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

// Encyclopedia: Vehicles / Landmarks (Phase 28). ?section=landmarks deep-links the landmark library.
export default function EncyclopediaBrowser() {
  const [params, setParams] = useSearchParams();
  const section = params.get("section") === "landmarks" ? "landmarks" : "vehicles";
  const pick = (id) => setParams((p) => {
    const next = new URLSearchParams(p);
    if (id === "landmarks") next.set("section", "landmarks");
    else next.delete("section");
    return next;
  }, { replace: true });
  return (
    <div data-testid="encyclopedia-browser">
      <div className="mb-5">
        <CategoryToggle value={section} onChange={pick} testid="encyclopedia-section"
          options={[{ id: "vehicles", label: "Vehicles", Icon: Car }, { id: "landmarks", label: "Landmarks", Icon: Landmark }]} />
      </div>
      {section === "landmarks" ? <LandmarkLibrary /> : <VehicleEncyclopedia />}
    </div>
  );
}
