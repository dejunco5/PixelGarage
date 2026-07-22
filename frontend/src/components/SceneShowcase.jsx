import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Trophy, Heart } from "lucide-react";
import api from "@/lib/api";
import SpriteVignette from "@/components/SpriteVignette";
import SceneGallery from "@/components/SceneGallery";

// Discover-tab Scenes module: a "Scene of the Week" hero (most-reacted scene of
// the last 7 days, else newest) sitting directly above the reused Recent Scenes
// strip, so the whole thing reads as one cohesive feature. Hidden until the
// community has at least a few scenes.
export default function SceneShowcase() {
  const [data, setData] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    let alive = true;
    api
      .get("/community/scene-of-week")
      .then(({ data }) => alive && setData(data))
      .catch(() => alive && setData({ featured: null, total: 0 }));
    return () => {
      alive = false;
    };
  }, []);

  if (!data || !data.featured || (data.total || 0) < 3) return null;
  const f = data.featured;
  const hearts = f.reactions?.heart || 0;
  const name = `${f.make || ""} ${f.model || ""}`.trim() || "Vehicle";

  return (
    <section data-testid="scene-showcase" className="space-y-5">
      <div>
        <h2 className="mb-3 flex items-center gap-2 font-fredoka text-base font-bold text-foreground">
          <Trophy className="h-4 w-4 text-amber-500" /> Scene of the Week
        </h2>
        <button
          type="button"
          data-testid="scene-of-week-hero"
          onClick={() => f.user_id && navigate(`/u/${f.user_id}`)}
          className="card-cozy flex w-full items-center gap-4 p-4 text-left transition-transform hover:-translate-y-0.5 hover:border-primary"
        >
          <div className="relative h-28 w-28 shrink-0 overflow-hidden rounded-xl border-2 border-border bg-muted sm:h-36 sm:w-36">
            {f.sprite_image && (
              <img
                src={f.sprite_image}
                alt={name}
                loading="lazy"
                className="h-full w-full object-cover"
              />
            )}
            <SpriteVignette />
            <span className="absolute left-1.5 top-1.5 flex items-center gap-1 rounded-full bg-amber-500 px-2 py-0.5 font-fredoka text-[10px] font-bold uppercase tracking-wide text-white shadow">
              <Trophy className="h-3 w-3" /> Featured
            </span>
          </div>
          <div className="min-w-0 flex-1">
            <h3 className="truncate font-fredoka text-lg font-bold text-foreground">{name}</h3>
            <p className="mt-0.5 truncate font-nunito text-sm text-muted-foreground">
              by {f.user_name || "a driver"}
            </p>
            {hearts > 0 && (
              <span className="mt-2 inline-flex items-center gap-1 rounded-full bg-muted px-2 py-1 font-fredoka text-xs font-semibold text-foreground">
                <Heart className="h-3.5 w-3.5 text-rose-500" /> {hearts}
              </span>
            )}
            <p className="mt-2 font-nunito text-xs text-primary">Tap to view {f.user_name ? `${f.user_name}'s` : "the"} garage →</p>
          </div>
        </button>
      </div>

      <SceneGallery />
    </section>
  );
}
