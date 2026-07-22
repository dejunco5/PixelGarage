import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ChevronRight } from "lucide-react";
import api from "@/lib/api";
import SpriteVignette from "@/components/SpriteVignette";

// Highlights the most recent AI-scene sprites from the community as a horizontal
// showcase strip. Self-hides when there are no scenes yet.
export default function SceneGallery({ onOpenScenes }) {
  const [scenes, setScenes] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    let alive = true;
    api
      .get("/feed?scene=true&sort=newest&limit=12")
      .then(({ data }) => alive && setScenes(Array.isArray(data) ? data : []))
      .catch(() => alive && setScenes([]));
    return () => {
      alive = false;
    };
  }, []);

  if (!scenes || scenes.length === 0) return null;

  return (
    <section data-testid="scene-gallery" className="mb-6">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="flex items-center gap-2 font-fredoka text-base font-bold text-foreground">
          <Sparkles className="h-4 w-4 text-primary" /> Recent Scenes
        </h2>
        {onOpenScenes && (
          <button
            type="button"
            data-testid="scene-gallery-see-all"
            onClick={onOpenScenes}
            className="flex items-center gap-1 font-fredoka text-xs font-semibold text-primary transition-opacity hover:opacity-70"
          >
            See all <ChevronRight className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      <div className="-mx-1 flex gap-3 overflow-x-auto px-1 pb-2">
        {scenes.map((item) => (
          <button
            key={item.id}
            type="button"
            data-testid={`scene-gallery-item-${item.id}`}
            onClick={() => item.user_id && navigate(`/u/${item.user_id}`)}
            title={`${item.make || ""} ${item.model || ""}`.trim()}
            className="group relative w-36 shrink-0 overflow-hidden rounded-xl border-2 border-border bg-card transition-transform hover:-translate-y-1 hover:border-primary"
          >
            <div className="relative aspect-square w-full overflow-hidden bg-muted">
              {item.sprite_image && (
                <img
                  src={item.sprite_image}
                  alt={`${item.make || ""} ${item.model || ""}`.trim()}
                  loading="lazy"
                  className="h-full w-full object-cover"
                />
              )}
              <SpriteVignette />
            </div>
            <div className="truncate px-2 py-1.5 text-left">
              <p className="truncate font-fredoka text-xs font-bold text-foreground">
                {item.make} {item.model}
              </p>
              <p className="truncate font-nunito text-[11px] text-muted-foreground">
                {item.user_name || "A driver"}
              </p>
            </div>
          </button>
        ))}
      </div>
    </section>
  );
}
