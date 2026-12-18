import { useCallback, useEffect, useRef, useState } from "react";
import { Heart, Loader2, MapPin, MapPinCheck } from "lucide-react";
import api from "@/lib/api";
import { CardTitle, CardDetails, CardDetail, CardFooter, INFO_INLINE_ICON_CLASS } from "@/components/InfoBlocks";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import CommentCount from "@/components/CommentCount";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import { LandmarkImage } from "@/components/LandmarkMedia";
import { categoryOf, placeLine } from "@/lib/landmarks";
import { fmtDistanceAway } from "@/lib/eventUtils";
import { landmarkParams } from "@/lib/landmarkFilters";

const PAGE = 24;

// Category line under the name, then the place line with the inline pin (same pattern as vehicle/route cards).
function LandmarkCardDetails({ lm, prefix }) {
  const cat = categoryOf(lm.category);
  return (
    <CardDetails>
      <CardDetail icon={cat.Icon} testid={`${prefix}-category-${lm.id}`}>{cat.label}</CardDetail>
      {placeLine(lm) && (
        <CardDetail testid={`${prefix}-place-${lm.id}`}>
          <MapPin className={INFO_INLINE_ICON_CLASS} />{placeLine(lm)}
          {lm.distance_km != null && <span> · {fmtDistanceAway(lm.distance_km)}</span>}
        </CardDetail>
      )}
    </CardDetails>
  );
}

export function LandmarkCard({ lm, onOpen }) {
  const store = useReactionStore();
  const hearts = (store?.map[reactionKey("landmark", lm.id)]?.counts || lm.reactions)?.heart ?? lm.heart_count ?? 0;
  return (
    <button type="button" data-testid={`landmark-card-${lm.id}`} onClick={() => onOpen(lm)}
      className="card-cozy group relative flex h-full w-full flex-col overflow-hidden p-0 text-left transition-transform duration-150 hover:-translate-y-0.5">
      <div className="relative h-36 w-full overflow-hidden bg-muted">
        <LandmarkImage lm={lm} testid={`landmark-card-image-${lm.id}`} />
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <CardTitle>{lm.name}</CardTitle>
        <LandmarkCardDetails lm={lm} prefix="landmark-card" />
        <CardFooter>
          <span data-testid={`landmark-card-checkins-${lm.id}`} title="Check-ins" className="flex items-center gap-1 font-data text-body text-muted-foreground">
            <MapPinCheck className="icon-sm" /> {(lm.checkin_count || 0).toLocaleString()}
          </span>
          <span className="flex shrink-0 items-center gap-2">
            <CommentCount count={lm.comment_count} targetType="landmark" targetId={lm.id} testid={`landmark-card-comments-${lm.id}`} />
            <span data-testid={`landmark-card-hearts-${lm.id}`} title="Hearts" className="flex items-center gap-1 font-data text-body text-muted-foreground">
              <Heart className="icon-sm" /> {hearts}
            </span>
          </span>
        </CardFooter>
      </div>
    </button>
  );
}

// One member check-in (REQ-347): their photo there (or the landmark's) and the landmark; no member or date (owner, 2026-12).
export function CheckinCard({ c, onOpen }) {
  return (
    <button type="button" data-testid={`checkin-card-${c.id}`} onClick={() => onOpen(c)}
      className="card-cozy group relative flex h-full w-full flex-col overflow-hidden p-0 text-left transition-transform duration-150 hover:-translate-y-0.5">
      <div className="relative h-36 w-full overflow-hidden bg-muted">
        <LandmarkImage lm={{ category: c.category, thumb: c.photo || c.thumb }} testid={`checkin-card-image-${c.id}`} />
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <CardTitle>{c.name}</CardTitle>
        <LandmarkCardDetails lm={c} prefix="checkin-card" />
        <CardFooter>
          <span data-testid={`checkin-card-checkins-${c.id}`} title="Check-ins" className="flex items-center gap-1 font-data text-body text-muted-foreground">
            <MapPinCheck className="icon-sm" /> {(c.checkin_count || 0).toLocaleString()}
          </span>
          <span data-testid={`checkin-card-hearts-${c.id}`} title="Hearts" className="flex items-center gap-1 font-data text-body text-muted-foreground">
            <Heart className="icon-sm" /> {c.heart_count || 0}
          </span>
        </CardFooter>
      </div>
    </button>
  );
}

// Community → Landmarks: members' recent check-ins (Phase 28) with name search, category/country filters and sorts.
export default function LandmarksPanel({ search = "", categories = [], countries = [], sort = "newest", me = null }) {
  const { openLandmark } = useLandmarkDrawer();
  const [items, setItems] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [more, setMore] = useState(false);
  const [error, setError] = useState(false);
  const [q, setQ] = useState(search.trim());
  const seq = useRef(0);
  useEffect(() => {
    const t = setTimeout(() => setQ(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);
  const effSort = sort === "nearest" && !me ? "newest" : sort;
  const params = useCallback((skip) => ({ ...landmarkParams({ q, cats: categories, countries, sort: effSort, me }), skip, limit: PAGE }),
    [q, categories, countries, effSort, me]);

  const load = useCallback(() => {
    const s = ++seq.current;
    setItems(null);
    setError(false);
    api.get("/landmarks/checkins", { params: params(0) })
      .then(({ data }) => { if (s !== seq.current) return; setItems(data.items); setHasMore(data.has_more); })
      .catch(() => { if (s === seq.current) setError(true); });
  }, [params]);
  useEffect(() => { load(); }, [load]);

  const loadMore = () => {
    setMore(true);
    api.get("/landmarks/checkins", { params: params(items.length) })
      .then(({ data }) => { setItems((x) => [...x, ...data.items]); setHasMore(data.has_more); })
      .finally(() => setMore(false));
  };

  if (error) return <LoadError testid="landmarks-load-error" what="check-ins" onRetry={load} />;
  if (items === null) return <SkeletonFeedGrid count={6} />;
  const filtered = q || categories.length || countries.length;
  if (!items.length) {
    return <EmptyState testid="landmarks-empty" variant={filtered ? "filtered" : undefined} title="No check-ins here yet"
      description={filtered ? "Try another search or filter." : "When members check in at landmarks, their visits show up here."} />;
  }
  return (
    <>
      <div data-testid="checkins-grid" className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
        {items.map((c) => <CheckinCard key={c.id} c={c} onOpen={(x) => openLandmark(x.landmark_id)} />)}
      </div>
      {hasMore && (
        <div className="mt-8 flex justify-center">
          <button type="button" data-testid="landmarks-load-more" onClick={loadMore} disabled={more} className="btn-ghost-cozy btn-md disabled:opacity-50">
            {more && <Loader2 className="icon-md animate-spin" />} Load more
          </button>
        </div>
      )}
    </>
  );
}
