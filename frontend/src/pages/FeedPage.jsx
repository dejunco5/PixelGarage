import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Rss, Loader2, User, MapPin } from "lucide-react";
import api from "@/lib/api";
import MediaToggle from "@/components/MediaToggle";
import { formatWhen } from "@/lib/mapUtils";
import { useAuth } from "@/context/AuthContext";

const PAGE = 24;

function FeedCard({ item, mode }) {
  const img = mode === "photo" ? item.original_image : item.sprite_image || item.original_image;
  return (
    <div
      data-testid={`feed-card-${item.id}`}
      className="group flex flex-col overflow-hidden border border-cyan-400/20 bg-[#0b0c10]"
    >
      <div className="relative aspect-video overflow-hidden bg-black">
        <img
          src={img}
          alt={`${item.make} ${item.model}`}
          className="h-full w-full object-cover transition-transform duration-200 group-hover:scale-105"
        />
        {item.lat != null && (
          <span className="absolute right-2 top-2 flex items-center gap-1 border border-cyan-400/40 bg-black/70 px-2 py-0.5 font-mono text-[9px] uppercase tracking-widest text-cyan-400">
            <MapPin className="h-3 w-3" />
            {item.location_precision === "obscured" ? "approx" : "located"}
          </span>
        )}
      </div>
      <div className="flex flex-col gap-1 p-3">
        <p className="font-display text-base font-bold tracking-tight text-white">
          {item.make} <span className="text-cyan-400">{item.model}</span>
        </p>
        <p className="font-mono text-[10px] uppercase tracking-widest text-[#A0AAB2]">
          {[item.year, item.color].filter(Boolean).join(" · ") || "—"}
        </p>
        <div className="mt-2 flex items-center justify-between font-mono text-[10px] text-[#4A5568]">
          <span className="flex items-center gap-1">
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
  const [mode, setMode] = useState("sprite");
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
          <Rss className="h-6 w-6 text-cyan-400" />
          <h1 className="font-display text-3xl font-black tracking-tighter sm:text-4xl">
            GLOBAL FEED
          </h1>
        </div>
        <MediaToggle mode={mode} setMode={setMode} />
      </div>

      {items === null ? (
        <div className="flex justify-center py-20">
          <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
        </div>
      ) : items.length === 0 ? (
        <div className="border border-cyan-400/20 bg-[#0b0c10] p-16 text-center font-mono text-xs uppercase tracking-[0.2em] text-[#4A5568]">
          No scans yet — be the first to add one.
        </div>
      ) : (
        <>
          <div
            data-testid="feed-grid"
            className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
          >
            {items.map((item) => (
              <FeedCard key={item.id} item={item} mode={mode} />
            ))}
          </div>
          {hasMore && (
            <div className="mt-8 flex justify-center">
              <button
                data-testid="feed-load-more"
                onClick={loadMore}
                disabled={loadingMore}
                className="flex items-center gap-2 border border-cyan-400 px-6 py-3 font-mono text-xs font-bold uppercase tracking-[0.15em] text-cyan-400 transition-colors duration-150 hover:bg-cyan-400 hover:text-black disabled:opacity-50"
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
