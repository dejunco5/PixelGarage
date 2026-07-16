import { useState, useEffect, useCallback, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import {
  Route as RouteIcon, Loader2, Plus, Radio, MousePointerClick, Upload,
  MapPin, Clock, Globe, Lock, User, Car,
} from "lucide-react";
import api from "@/lib/api";
import AdSlot from "@/components/AdSlot";
import { useAuth } from "@/context/AuthContext";
import { formatDistance, formatDuration, formatDrivenDate, parseGpx } from "@/lib/routeUtils";
import FilterSortMenu from "@/components/FilterSortMenu";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";

const PAGE = 30;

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

function RouteCard({ r, showDriver }) {
  return (
    <Link
      to={`/routes/${r.id}`}
      data-testid={`route-card-${r.id}`}
      className="card-cozy group flex flex-col gap-3 p-5 transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="font-fredoka text-lg font-bold leading-tight text-foreground group-hover:text-primary">
          {r.name}
        </h3>
        <span
          className={`flex shrink-0 items-center gap-1 rounded-full border-2 px-2 py-0.5 font-fredoka text-[11px] font-semibold ${
            r.visibility === "public"
              ? "border-primary/40 bg-primary/10 text-primary"
              : "border-border bg-muted text-muted-foreground"
          }`}
        >
          {r.visibility === "public" ? <Globe className="h-3 w-3" /> : <Lock className="h-3 w-3" />}
          {r.visibility === "public" ? "Public" : "Unlisted"}
        </span>
      </div>

      {r.description && (
        <p className="line-clamp-2 font-nunito text-sm text-muted-foreground">{r.description}</p>
      )}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 font-nunito text-sm text-muted-foreground">
        <span className="flex items-center gap-1.5 font-semibold text-foreground">
          <RouteIcon className="h-4 w-4 text-primary" /> {formatDistance(r.distance_km)}
        </span>
        {r.duration_sec != null && (
          <span className="flex items-center gap-1.5">
            <Clock className="h-4 w-4" /> {formatDuration(r.duration_sec)}
          </span>
        )}
        <span className="flex items-center gap-1.5">
          <MapPin className="h-4 w-4" /> {formatDrivenDate(r.driven_at)}
        </span>
      </div>

      <div className="mt-auto flex items-center justify-between gap-2 pt-1">
        {r.vehicle ? (
          <span className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-foreground">
            <Car className="h-3.5 w-3.5 text-primary" />
            {r.vehicle.make} {r.vehicle.model}
          </span>
        ) : (
          <span />
        )}
        {showDriver && (
          <span className="flex items-center gap-1.5">
            {r.user_picture ? (
              <img src={r.user_picture} alt="" className="h-6 w-6 rounded-full object-cover" />
            ) : (
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary/15 text-primary">
                <User className="h-3 w-3" />
              </span>
            )}
            <span className="font-fredoka text-xs font-semibold text-muted-foreground">
              {r.user_name || "Anon"}
            </span>
          </span>
        )}
      </div>
    </Link>
  );
}

function NewRouteDialog({ open, onOpenChange }) {
  const navigate = useNavigate();
  const fileRef = useRef(null);

  const onGpx = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const points = parseGpx(text);
      if (points.length < 2) {
        toast.error("Couldn't find a track in that GPX file.");
        return;
      }
      onOpenChange(false);
      navigate("/routes/new?mode=gpx", { state: { points } });
    } catch {
      toast.error("Failed to read the GPX file.");
    } finally {
      e.target.value = "";
    }
  };

  const opt =
    "flex w-full items-center gap-3 rounded-xl border-2 border-b-4 border-border bg-card px-4 py-4 text-left font-fredoka font-semibold text-foreground transition-transform hover:bg-muted active:translate-y-1 active:border-b-2";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent data-testid="new-route-dialog" className="max-w-md rounded-2xl border-2 border-border">
        <DialogHeader>
          <DialogTitle className="font-fredoka text-2xl">New route</DialogTitle>
          <DialogDescription className="font-nunito">Choose how you want to log this drive.</DialogDescription>
        </DialogHeader>
        <div className="space-y-3 py-1">
          <button
            data-testid="new-route-live"
            onClick={() => {
              onOpenChange(false);
              navigate("/routes/new?mode=live");
            }}
            className={opt}
          >
            <Radio className="h-5 w-5 text-primary" />
            <span>
              Record live
              <span className="block font-nunito text-xs font-normal text-muted-foreground">
                Auto-track GPS while the app is open
              </span>
            </span>
          </button>
          <button
            data-testid="new-route-manual"
            onClick={() => {
              onOpenChange(false);
              navigate("/routes/new?mode=manual");
            }}
            className={opt}
          >
            <MousePointerClick className="h-5 w-5 text-primary" />
            <span>
              Draw on map
              <span className="block font-nunito text-xs font-normal text-muted-foreground">
                Tap points to build a route
              </span>
            </span>
          </button>
          <button data-testid="new-route-gpx" onClick={() => fileRef.current?.click()} className={opt}>
            <Upload className="h-5 w-5 text-primary" />
            <span>
              Import GPX
              <span className="block font-nunito text-xs font-normal text-muted-foreground">
                Upload a track from another app
              </span>
            </span>
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".gpx,application/gpx+xml,text/xml"
            className="hidden"
            data-testid="gpx-file-input"
            onChange={onGpx}
          />
        </div>
      </DialogContent>
    </Dialog>
  );
}

export default function RoutesPage() {
  const [mine, setMine] = useState(null);
  const [feed, setFeed] = useState(null);
  const [mineMore, setMineMore] = useState(false);
  const [feedMore, setFeedMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [newOpen, setNewOpen] = useState(false);
  const [sortBy, setSortBy] = useState("newest");
  const [sourceFilter, setSourceFilter] = useState("all");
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

  const qs = `sort=${sortBy}&source=${sourceFilter}`;

  useEffect(() => {
    let active = true;
    api
      .get(`/routes?skip=0&limit=${PAGE}&${qs}`)
      .then(({ data }) => {
        if (!active) return;
        setMine(data);
        setMineMore(data.length === PAGE);
      })
      .catch((e) => active && !handle401(e) && setMine([]));
    api
      .get(`/routes/feed?skip=0&limit=${PAGE}&${qs}`)
      .then(({ data }) => {
        if (!active) return;
        setFeed(data);
        setFeedMore(data.length === PAGE);
      })
      .catch((e) => active && !handle401(e) && setFeed([]));
    return () => {
      active = false;
    };
  }, [handle401, qs]);

  const loadMore = async (which) => {
    if (loadingMore) return;
    setLoadingMore(true);
    try {
      if (which === "mine") {
        const { data } = await api.get(`/routes?skip=${mine.length}&limit=${PAGE}&${qs}`);
        setMine((prev) => [...prev, ...data]);
        setMineMore(data.length === PAGE);
      } else {
        const { data } = await api.get(`/routes/feed?skip=${feed.length}&limit=${PAGE}&${qs}`);
        setFeed((prev) => [...prev, ...data]);
        setFeedMore(data.length === PAGE);
      }
    } catch (e) {
      handle401(e);
    } finally {
      setLoadingMore(false);
    }
  };

  const Empty = ({ text }) => (
    <div className="card-cozy p-12 text-center font-nunito text-sm text-muted-foreground">{text}</div>
  );

  const Grid = ({ list, showDriver, hasMore, which }) =>
    list === null ? (
      <div className="flex justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    ) : list.length === 0 ? (
      <Empty
        text={
          showDriver
            ? "No public routes yet — be the first to share one!"
            : "You haven't logged any routes yet. Tap New Route to start."
        }
      />
    ) : (
      <>
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {list.map((r) => (
            <RouteCard key={r.id} r={r} showDriver={showDriver} />
          ))}
        </div>
        {hasMore && (
          <div className="mt-8 flex justify-center">
            <button
              data-testid={`routes-load-more-${which}`}
              onClick={() => loadMore(which)}
              disabled={loadingMore}
              className="flex items-center gap-2 rounded-xl border-2 border-b-4 border-border bg-card px-6 py-3 font-fredoka font-semibold text-foreground transition-transform hover:bg-muted active:translate-y-1 active:border-b-2 disabled:opacity-60"
            >
              {loadingMore && <Loader2 className="h-4 w-4 animate-spin" />} Load more
            </button>
          </div>
        )}
      </>
    );

  return (
    <div data-testid="routes-page">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <RouteIcon className="h-5 w-5" />
          </span>
          <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Routes
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <FilterSortMenu
            testid="routes-filter-sort"
            activeCount={sourceFilter !== "all" ? 1 : 0}
            sections={[
              {
                key: "source",
                label: "Recorded via",
                value: sourceFilter,
                onChange: setSourceFilter,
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
          <button
            data-testid="new-route-btn"
            onClick={() => setNewOpen(true)}
            className="btn-primary-cozy flex items-center gap-2 px-5 py-2.5"
          >
            <Plus className="h-4 w-4" /> New Route
          </button>
        </div>
      </div>
      <p className="mb-8 max-w-2xl font-nunito text-base text-muted-foreground">
        Log the drives worth remembering. Record live as you roll, sketch a path on the map, or import
        a GPX — each route saved with distance, time, and the weather you drove through. Where to next?
      </p>

      <Tabs defaultValue="mine">
        <TabsList className="mb-6 font-fredoka">
          <TabsTrigger value="mine" data-testid="routes-tab-mine">
            My Routes {Array.isArray(mine) && `(${mine.length})`}
          </TabsTrigger>
          <TabsTrigger value="explore" data-testid="routes-tab-explore">
            Explore
          </TabsTrigger>
        </TabsList>
        <TabsContent value="mine">
          <Grid list={mine} showDriver={false} hasMore={mineMore} which="mine" />
        </TabsContent>
        <TabsContent value="explore">
          <Grid list={feed} showDriver hasMore={feedMore} which="feed" />
        </TabsContent>
      </Tabs>

      <AdSlot slot="" testid="ad-routes-bottom" className="mt-8" />

      <NewRouteDialog open={newOpen} onOpenChange={setNewOpen} />
    </div>
  );
}
