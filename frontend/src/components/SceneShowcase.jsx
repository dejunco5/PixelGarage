import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Trophy, Heart, User } from "lucide-react";
import api from "@/lib/api";
import SpriteVignette from "@/components/SpriteVignette";
import ScenePopout from "@/components/ScenePopout";

// Discover-tab "Scenes of the Week": the top 3 scenes ranked by reactions over
// the last 7 days (falling back to newest). Tapping a card opens the sprite
// popout; tapping the driver opens their profile. Self-hides with no scenes.
export default function SceneShowcase() {
  const [scenes, setScenes] = useState(null);
  const [popScene, setPopScene] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    let alive = true;
    api
      .get("/community/scene-of-week")
      .then(({ data }) => alive && setScenes(Array.isArray(data?.scenes) ? data.scenes : []))
      .catch(() => alive && setScenes([]));
    return () => {
      alive = false;
    };
  }, []);

  if (!scenes || scenes.length === 0) return null;

  return (
    <section data-testid="scene-showcase" className="space-y-3">
      <h2 className="flex items-center gap-2 font-fredoka text-base font-bold text-foreground">
        <Trophy className="h-4 w-4 text-amber-500" /> Scenes of the Week
      </h2>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {scenes.map((s, i) => {
          const hearts = s.reactions?.heart || 0;
          const name = `${s.make || ""} ${s.model || ""}`.trim() || "Vehicle";
          return (
            <div
              key={s.id}
              role="button"
              tabIndex={0}
              data-testid={`scene-of-week-item-${s.id}`}
              onClick={() => setPopScene(s)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  setPopScene(s);
                }
              }}
              className="card-cozy flex cursor-pointer flex-col overflow-hidden p-0 text-left transition-transform hover:-translate-y-0.5 hover:border-primary"
            >
              <div className="relative aspect-square w-full overflow-hidden bg-muted">
                {s.sprite_image && (
                  <img
                    src={s.sprite_image}
                    alt={name}
                    loading="lazy"
                    className="h-full w-full object-cover"
                  />
                )}
                <SpriteVignette />
                {i === 0 && (
                  <span className="absolute left-1.5 top-1.5 flex items-center gap-1 rounded-full bg-amber-500 px-2 py-0.5 font-fredoka text-[10px] font-bold uppercase tracking-wide text-white shadow">
                    <Trophy className="h-3 w-3" /> Featured
                  </span>
                )}
                {hearts > 0 && (
                  <span className="absolute bottom-1.5 right-1.5 inline-flex items-center gap-1 rounded-full bg-black/55 px-2 py-0.5 font-fredoka text-[11px] font-semibold text-white backdrop-blur-sm">
                    <Heart className="h-3 w-3 text-rose-400" /> {hearts}
                  </span>
                )}
              </div>
              <div className="px-3 py-2">
                <p className="truncate font-fredoka text-sm font-bold text-foreground">{name}</p>
                <button
                  type="button"
                  data-testid={`scene-of-week-driver-${s.id}`}
                  onClick={(e) => {
                    e.stopPropagation();
                    if (s.user_id) navigate(`/u/${s.user_id}`);
                  }}
                  disabled={!s.user_id}
                  className="mt-1 flex max-w-full items-center gap-1.5 transition-opacity hover:opacity-70 disabled:cursor-default disabled:opacity-100"
                  title={s.user_id ? "View driver profile" : undefined}
                >
                  {s.user_picture ? (
                    <img
                      src={s.user_picture}
                      alt="driver"
                      className="h-5 w-5 shrink-0 rounded-full object-cover"
                    />
                  ) : (
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
                      <User className="h-3 w-3" />
                    </span>
                  )}
                  <span className="truncate font-nunito text-xs text-muted-foreground">
                    {s.user_name || "a driver"}
                  </span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <ScenePopout scene={popScene} onClose={() => setPopScene(null)} />
    </section>
  );
}
