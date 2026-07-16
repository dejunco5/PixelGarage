import { useState, useEffect, useCallback } from "react";
import { Loader2, Radio, MousePointerClick, Upload } from "lucide-react";
import api from "@/lib/api";
import RouteFlipCard from "@/components/RouteFlipCard";
import FilterSortMenu from "@/components/FilterSortMenu";
import { useAuth } from "@/context/AuthContext";
import { useNavigate } from "react-router-dom";

const PAGE = 24;

const ROUTE_SORTS = [
  { id: "newest", label: "Newest" },
  { id: "oldest", label: "Oldest" },
  { id: "longest", label: "Longest" },
  { id: "shortest", label: "Shortest" },
];

const ROUTE_SOURCES = [
  { id: "all", label: "All" },
  { id: "live", label: "Live", Icon: Radio },
  { id: "manual", label: "Drawn", Icon: MousePointerClick },
  { id: "gpx", label: "GPX", Icon: Upload },
];

// Self-contained routes grid with its own filter/sort + pagination.
// mine=true -> the user's own routes; otherwise the public feed.
export default function RoutesGrid({ mine = false }) {
  const endpoint = mine ? "/routes" : "/routes/feed";
  const [items, setItems] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [sortBy, setSortBy] = useState("newest");
  const [source, setSource] = useState("all");
  const { setUser } = useAuth();
  const navigate = useNavigate();

  const handle401 = useCallback(
    (err) => {
      if (err.response?.status === 401) {
        setUser(false);
        navigate("/login", { replace: true });
        return true;
      }
      return false;
    },
    [navigate, setUser]
  );

  const qs = `sort=${sortBy}&source=${source}`;

  useEffect(() => {
    let active = true;
    setItems(null);
    api
      .get(`${endpoint}?skip=0&limit=${PAGE}&${qs}`)
      .then(({ data }) => {
        if (!active) return;
        setItems(data);
        setHasMore(data.length === PAGE);
      })
      .catch((e) => active && !handle401(e) && setItems([]));
    return () => {
      active = false;
    };
  }, [endpoint, qs, handle401]);

  const loadMore = async () => {
    setLoadingMore(true);
    try {
      const { data } = await api.get(`${endpoint}?skip=${items.length}&limit=${PAGE}&${qs}`);
      setItems((prev) => [...prev, ...data]);
      setHasMore(data.length === PAGE);
    } catch (e) {
      handle401(e);
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <div>
      <div className="mb-6 flex items-center justify-between gap-3">
        <span className="font-nunito text-sm text-muted-foreground">
          {mine ? "Your routes" : "Community routes"}
          {Array.isArray(items) && ` · ${items.length}`}
        </span>
        <FilterSortMenu
          testid="routes-grid-filter-sort"
          activeCount={source !== "all" ? 1 : 0}
          sections={[
            {
              key: "source",
              label: "Recorded via",
              value: source,
              onChange: setSource,
              defaultId: "all",
              options: ROUTE_SOURCES,
            },
            {
              key: "sort",
              label: "Sort by",
              value: sortBy,
              onChange: setSortBy,
              defaultId: "newest",
              options: ROUTE_SORTS,
            },
          ]}
        />
      </div>

      {items === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : items.length === 0 ? (
        <div className="card-cozy p-16 text-center font-nunito text-sm text-muted-foreground">
          {mine
            ? "You haven't logged any routes yet. Head to the Route tab to record one!"
            : "No public routes yet — be the first to share a drive!"}
        </div>
      ) : (
        <>
          <div
            data-testid="routes-grid"
            className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
          >
            {items.map((r) => (
              <RouteFlipCard key={r.id} r={r} showDriver={!mine} />
            ))}
          </div>
          {hasMore && (
            <div className="mt-8 flex justify-center">
              <button
                data-testid="routes-grid-load-more"
                onClick={loadMore}
                disabled={loadingMore}
                className="btn-ghost-cozy flex items-center gap-2 px-6 py-3 disabled:opacity-50"
              >
                {loadingMore && <Loader2 className="h-4 w-4 animate-spin" />}
                Load More
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
