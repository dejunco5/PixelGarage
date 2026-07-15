import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Rss, Loader2, User, MapPin } from "lucide-react";
import api from "@/lib/api";
import CardMediaToggle from "@/components/CardMediaToggle";
import AdSlot from "@/components/AdSlot";
import { formatWhen } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";

const PAGE = 24;

function FeedCard({ item }) {
  const hasSprite = Boolean(item.sprite_image);
  const [mode, setMode] = useState(hasSprite ? "sprite" : "photo");
  const img = mode === "sprite" && hasSprite ? item.sprite_image : item.original_image;
  return (
    <div
      data-testid={`feed-card-${item.id}`}
      className="card-cozy group flex flex-col overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1"
    >
      <div className="relative aspect-video overflow-hidden bg-muted">
        <img
          key={mode}
          src={img}
          alt={`${item.make} ${item.model}`}
          className="h-full w-full object-cover animate-in fade-in duration-300"
        />
        {hasSprite && (
          <div className="absolute left-2 top-2">
            <CardMediaToggle mode={mode} setMode={setMode} testid={`feed-toggle-${item.id}`} />
          </div>
        )}
        {item.lat != null && (
          <span className="chip absolute right-2 top-2 !py-0.5 text-xs">
            <MapPin className="h-3 w-3" />
            {item.location_precision === "obscured" ? "approx" : "located"}
          </span>
        )}
      </div>
      <div className="flex flex-col gap-1 p-3">
        <p className="font-fredoka text-base font-semibold text-foreground">
          {item.make} <span className="text-primary">{item.model}</span>
        </p>
        <p className="font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
          {[item.year, item.color].filter(Boolean).join(" · ") || "—"}
        </p>
        <div className="mt-2 flex items-center justify-between font-nunito text-xs text-muted-foreground">
          <span className="flex items-center gap-1 font-semibold">
            <User className="h-3 w-3" /> {item.user_name || "Anon"}
          </span>
          <span>{formatWhen(item.created_at)}</span>
        </div>
      </div>
    </div>
  );
}

export default function FeedPage() {
  const [items, setItems] = useState(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const { setUser } = useAuth();
  const navigate = useNavigate();

  const load = useCallback(
    async (skip) => {
      try {
        const { data } = await api.get(`/feed?limit=${PAGE}&skip=${skip}`);
        setHasMore(data.length === PAGE);
        setItems((prev) => (skip === 0 ? data : [...(prev || []), ...data]));
      } catch (err) {
        if (err.response?.status === 401) {
          setUser(false);
          navigate("/login", { replace: true });
          return;
        }
        setItems([]);
      }
    },
    [navigate, setUser]
  );

  useEffect(() => {
    load(0);
  }, [load]);

  const loadMore = async () => {
    setLoadingMore(true);
    await load(items.length);
    setLoadingMore(false);
  };

  return (
    <div data-testid="feed-page">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/15 text-primary">
            <Rss className="h-5 w-5" />
          </span>
          <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Global Feed
          </h1>
        </div>
      </div>

      {items === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : items.length === 0 ? (
        <div className="card-cozy p-16 text-center font-nunito text-sm text-muted-foreground">
          No scans yet — be the first to add one.
        </div>
      ) : (
        <>
          <AdSlot slot="" className="mb-6" />
          <div
            data-testid="feed-grid"
            className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3"
          >
            {items.map((item) => (
              <FeedCard key={item.id} item={item} />
            ))}
          </div>
          {hasMore && (
            <div className="mt-8 flex justify-center">
              <button
                data-testid="feed-load-more"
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
