import { FRAME_CLASS } from "@/lib/frames";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Trophy, Heart, User } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import SpriteVignette from "@/components/SpriteVignette";
import MediaPopout from "@/components/MediaPopout";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";

// Discover-tab "Scenes of the Week": the top 3 scenes ranked by reactions over
// the last 7 days (falling back to newest). Rendered as a horizontal strip that
// mirrors the Recent Scenes gallery. Tapping a card opens the sprite popout;
// tapping the driver opens their profile. Self-hides with no scenes.
export default function SceneShowcase() {
  const [scenes, setScenes] = useState(null);
  const [popScene, setPopScene] = useState(null);
  const navigate = useNavigate();
  const store = useReactionStore();
  const seedReactions = store?.seedReactions;

  useEffect(() => {
    let alive = true;
    api
      .get("/community/scene-of-week")
      .then(({ data }) => {
        if (!alive) return;
        const list = Array.isArray(data?.scenes) ? data.scenes : [];
        seedReactions?.(list);
        setScenes(list);
      })
      .catch(() => alive && setScenes([]));
    return () => {
      alive = false;
    };
  }, [seedReactions]);

  if (!scenes || scenes.length === 0) return null;

  return (
    <section data-testid="scene-showcase" className="mb-6">
      <div className="mb-3 flex items-center gap-2">
        <h2 className="flex items-center gap-2 font-fredoka text-base font-bold text-foreground">
          <Trophy className="h-4 w-4 text-amber-500" /> Scenes of the Week
        </h2>
      </div>

      <div className="-mx-1 flex gap-3 overflow-x-auto px-1 pb-2">
        {scenes.map((s, i) => {
          const entry = store?.map[reactionKey("vehicle", s.id)];
          const hearts = entry ? entry.counts?.heart || 0 : s.reactions?.heart || 0;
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
              title={name}
              className="group relative w-36 shrink-0 cursor-pointer overflow-hidden rounded-xl border-2 border-border bg-card transition-transform hover:-translate-y-1 hover:border-primary"
            >
              <div className="relative aspect-square w-full overflow-hidden bg-muted">
                {s.sprite_image && (
                  <img
                    src={mediaUrl(s.sprite_image)}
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
              <div className="px-2 py-1.5 text-left">
                <p className="truncate font-fredoka text-xs font-bold text-foreground">
                  {s.make} {s.model}
                </p>
                <button
                  type="button"
                  data-testid={`scene-of-week-driver-${s.id}`}
                  onClick={(e) => {
                    e.stopPropagation();
                    if (s.user_id) navigate(`/u/${s.user_id}`);
                  }}
                  disabled={!s.user_id}
                  className="mt-0.5 flex max-w-full items-center gap-1.5 transition-opacity hover:opacity-70 disabled:cursor-default disabled:opacity-100"
                  title={s.user_id ? "View driver profile" : undefined}
                >
                  {s.user_picture ? (
                    <img
                      src={mediaUrl(s.user_picture)}
                      alt="driver"
                      className={`h-4 w-4 shrink-0 rounded-full object-cover ${FRAME_CLASS[s.user_avatar_frame] || ""}`}
                    />
                  ) : (
                    <span className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[s.user_avatar_frame] || ""}`}>
                      <User className="h-2.5 w-2.5" />
                    </span>
                  )}
                  <span className="truncate font-nunito text-[11px] text-muted-foreground">
                    {s.user_name || "A driver"}
                  </span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <MediaPopout
        item={popScene}
        open={Boolean(popScene)}
        onClose={() => setPopScene(null)}
      />
    </section>
  );
}
