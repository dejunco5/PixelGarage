import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Heart, Landmark, Loader2, MapPin, MapPinCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import api from "@/lib/api";
import { CardTitle, CardDetails, CardDetail, CardPills, CardFooter, InfoPill } from "@/components/InfoBlocks";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";
import { useLandmarkDrawer } from "@/context/LandmarkDrawerContext";
import CommentCount from "@/components/CommentCount";
import EmptyState from "@/components/EmptyState";
import LoadError from "@/components/LoadError";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import { LandmarkImage } from "@/components/LandmarkMedia";
import { categoryOf, placeLine } from "@/lib/landmarks";
import { fmtDistanceAway } from "@/lib/eventUtils";

const PAGE = 24;

export function LandmarkCard({ lm, onOpen }) {
  const store = useReactionStore();
  const hearts = (store?.map[reactionKey("landmark", lm.id)]?.counts || lm.reactions)?.heart ?? lm.heart_count ?? 0;
  const cat = categoryOf(lm.category);
  return (
    <button type="button" data-testid={`landmark-card-${lm.id}`} onClick={() => onOpen(lm)}
      className="card-cozy group relative flex h-full w-full flex-col overflow-hidden p-0 text-left transition-transform duration-150 hover:-translate-y-0.5">
      <div className="relative h-36 w-full overflow-hidden bg-muted">
        <LandmarkImage lm={lm} testid={`landmark-card-image-${lm.id}`} />
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <CardTitle>{lm.name}</CardTitle>
        <CardDetails>
          {placeLine(lm) && (
            <CardDetail icon={MapPin} testid={`landmark-card-place-${lm.id}`}>
              {placeLine(lm)}
              {lm.distance_km != null && <span> · {fmtDistanceAway(lm.distance_km)}</span>}
            </CardDetail>
          )}
        </CardDetails>
        <CardPills>
          <InfoPill size="sm" tone="primary" icon={cat.Icon} testid={`landmark-card-category-${lm.id}`}>{cat.label}</InfoPill>
        </CardPills>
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

// End-of-list entry point (REQ-315); the suggest page explains the level 5 unlock.
function SuggestLink() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
  return (
    <div data-testid="landmarks-suggest" className="mt-10 flex flex-col items-center gap-2 text-center">
      <p className="font-nunito text-body text-muted-foreground">Know a great place that's missing?</p>
      <button type="button" data-testid="landmarks-suggest-btn" className="btn-ghost-cozy btn-md"
        onClick={() => (user && !user.is_guest ? navigate("/landmarks/suggest") : promptSignup("Create a free account to suggest landmarks."))}>
        <Landmark className="icon-md text-primary" /> Suggest a landmark
      </button>
    </div>
  );
}

// Community → Landmarks: category filter + sorts (Most loved, Most visited, Nearest, Newest check-ins), paged.
export default function LandmarksPanel({ categories = [], sort = "loved", me = null }) {
  const { openLandmark } = useLandmarkDrawer();
  const { seedReactions } = useReactionStore();
  const [items, setItems] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [more, setMore] = useState(false);
  const [error, setError] = useState(false);
  const seq = useRef(0);
  const nearest = sort === "nearest" && me;
  const params = useCallback((skip) => ({
    category: categories.join(","), sort: nearest ? "nearest" : sort === "nearest" ? "loved" : sort, skip, limit: PAGE,
    ...(nearest ? { lat: me.lat, lng: me.lng } : {}),
  }), [categories, sort, me, nearest]);

  useEffect(() => {
    const s = ++seq.current;
    setItems(null);
    setError(false);
    api.get("/landmarks", { params: params(0) })
      .then(({ data }) => { if (s !== seq.current) return; seedReactions?.(data.items, "landmark"); setItems(data.items); setHasMore(data.has_more); })
      .catch(() => { if (s === seq.current) setError(true); });
  }, [params]); // eslint-disable-line react-hooks/exhaustive-deps -- seedReactions is stable

  const loadMore = () => {
    setMore(true);
    api.get("/landmarks", { params: params(items.length) })
      .then(({ data }) => { seedReactions?.(data.items, "landmark"); setItems((x) => [...x, ...data.items]); setHasMore(data.has_more); })
      .finally(() => setMore(false));
  };

  if (error) return <LoadError testid="landmarks-load-error" what="landmarks" onRetry={() => { setError(false); seq.current += 1; api.get("/landmarks", { params: params(0) }).then(({ data }) => { setItems(data.items); setHasMore(data.has_more); }).catch(() => setError(true)); }} />;
  if (items === null) return <SkeletonFeedGrid count={6} />;
  if (!items.length) return <><EmptyState testid="landmarks-empty" variant="filtered" title="No landmarks here" description="Try another category." /><SuggestLink /></>;
  return (
    <>
      <div data-testid="landmarks-grid" className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children">
        {items.map((lm) => <LandmarkCard key={lm.id} lm={lm} onOpen={(x) => openLandmark(x.id)} />)}
      </div>
      {hasMore && (
        <div className="mt-8 flex justify-center">
          <button type="button" data-testid="landmarks-load-more" onClick={loadMore} disabled={more} className="btn-ghost-cozy btn-md disabled:opacity-50">
            {more && <Loader2 className="icon-md animate-spin" />} Load more
          </button>
        </div>
      )}
      <SuggestLink />
    </>
  );
}
