import { useState, useEffect, useCallback } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import RouteCard from "@/components/RouteCard";
import { SkeletonFeedGrid } from "@/components/Skeleton";
import EmptyState from "@/components/EmptyState";
import { CreateButton } from "@/components/CreateMenu";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";

const PAGE = 24;

// Controlled routes grid. The parent owns search/sort/source (rendered in the
// shared control bar) and passes them in; this only fetches + renders + paginates.
export default function RoutesGrid({ mine = false, search = "", sort = "newest", source = "all", tag = "all", following = false, lat = null, lng = null }) {
  const endpoint = mine ? "/routes" : "/routes/feed";
  const origin = mine ? "/garage?tab=routes" : "/feed?tab=routes";
  const [showHint] = useState(() => {
    const key = mine ? "pg-garage-routes-hint" : "pg-feed-routes-hint";
    try {
      if (sessionStorage.getItem(key)) return false;
      sessionStorage.setItem(key, "1");
      return true;
    } catch {
      return true;
    }
  });
  const [items, setItems] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();

  const handle401 = useCallback(
    (err) => {
      // No login wall: a 401 on a personal fetch means the visitor is browsing
      // anonymously — treat as handled (show empty) instead of redirecting.
      return err.response?.status === 401;
    },
    []
  );

  const geo = lat != null && lng != null ? `&lat=${lat}&lng=${lng}` : "";
  const foll = following && !mine ? "&following=true" : "";
  const srcParam = Array.isArray(source) ? (source.length ? source.join(",") : "all") : source;
  const tagParam = Array.isArray(tag) ? (tag.length ? tag.join(",") : "all") : tag;
  const qs = `sort=${sort}&source=${srcParam}&tag=${tagParam}&q=${encodeURIComponent(search.trim())}${geo}${foll}`;

  const [loadErr, setLoadErr] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setItems(null);
    setLoadErr(false);
    api
      .get(`${endpoint}?skip=0&limit=${PAGE}&${qs}`)
      .then(({ data }) => {
        if (!active) return;
        setItems(data);
        setHasMore(data.length === PAGE);
      })
      .catch((e) => {
        if (!active) return;
        // Anonymous visitors (401) get the empty-state CTA; real failures offer a retry.
        if (!handle401(e)) setLoadErr(true);
        setItems([]);
      });
    return () => {
      active = false;
    };
  }, [endpoint, qs, handle401, retry]);

  // Reflect deletes made from the route drawer (opened over this grid).
  useEffect(() => {
    const onDeleted = (e) => {
      const rid = e.detail?.id;
      if (rid) setItems((prev) => (prev ? prev.filter((x) => x.id !== rid) : prev));
    };
    // ...and edits (visibility, vibes, notes) so cards update without a reload.
    const onUpdated = (e) => {
      const { id: rid, ...patch } = e.detail || {};
      if (rid) setItems((prev) => (prev ? prev.map((x) => (x.id === rid ? { ...x, ...patch } : x)) : prev));
    };
    window.addEventListener("pg:route-deleted", onDeleted);
    window.addEventListener("pg:route-updated", onUpdated);
    return () => {
      window.removeEventListener("pg:route-deleted", onDeleted);
      window.removeEventListener("pg:route-updated", onUpdated);
    };
  }, []);

  const loadMore = async () => {    setLoadingMore(true);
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

  const canDelete = mine && !user?.is_guest;
  const removeRoute = async (rid) => {
    try {
      await api.delete(`/routes/${rid}`);
      setItems((prev) => prev.filter((x) => x.id !== rid));
      toast.success("Route deleted");
    } catch (e) {
      if (!handle401(e)) toast.error("Couldn't delete this route. Please try again.");
    }
  };

  if (items === null) {
    return <SkeletonFeedGrid count={6} />;
  }
  if (loadErr) {
    return (
      <EmptyState testid="routes-load-error" title="Couldn't load routes" description="Please check your connection and try again.">
        <button type="button" data-testid="routes-retry" onClick={() => setRetry((n) => n + 1)} className="btn-ghost-cozy px-5 py-2.5 text-sm">Try again</button>
      </EmptyState>
    );
  }
  if (items.length === 0) {
    if (mine && user?.is_guest) {
      return (
        <EmptyState
          testid="routes-empty"
          variant="locked"
          title="Your routes start here"
          description="Create a free account to record live drives, draw routes, or import a GPX."
        >
          <button
            type="button"
            data-testid="routes-guest-signup"
            onClick={() => promptSignup("Create a free account to start mapping your drives — it's free.")}
            className="btn-primary-cozy px-6 py-3"
          >
            Create free account
          </button>
        </EmptyState>
      );
    }
    return (
      <EmptyState
        testid="routes-empty"
        variant={search.trim() ? "filtered" : "default"}
        title={search.trim() ? "No routes match" : mine ? "No routes yet" : "No drives shared yet"}
        description={
          search.trim()
            ? "Try a different search."
            : mine
            ? "Record, draw, or import your first drive."
            : "Be the first to share a scenic drive with the community!"
        }
      >
        {!search.trim() && !user?.is_guest && <CreateButton id="route" testid="routes-empty-create" />}
      </EmptyState>
    );
  }

  return (
    <>
      <div
        data-testid="routes-grid"
        className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 stagger-children"
      >
        {items.map((r, i) => (
          <RouteCard key={r.id} r={r} showDriver={!mine} showReactions={!mine} origin={origin} hint={showHint && i === 0} onDelete={canDelete ? removeRoute : undefined} />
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
            Load more
          </button>
        </div>
      )}
    </>
  );
}
