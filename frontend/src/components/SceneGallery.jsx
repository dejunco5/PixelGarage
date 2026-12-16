import { FRAME_CLASS } from "@/lib/frames";
import { SectionHeading } from "@/components/SectionHeading";
import { VehicleTitle } from "@/components/InfoBlocks";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ChevronRight, User } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import SpriteVignette from "@/components/SpriteVignette";
import MediaPopout from "@/components/MediaPopout";
import { useReactionStore } from "@/context/ReactionsContext";

// Highlights the most recent AI-scene sprites from the community as a horizontal
// showcase strip. Tapping a card opens the sprite popout; tapping the driver
// opens their profile. Self-hides when there are no scenes yet.
export default function SceneGallery({ onOpenScenes }) {
  const [scenes, setScenes] = useState(null);
  const [popScene, setPopScene] = useState(null);
  const navigate = useNavigate();
  const { seedReactions } = useReactionStore();

  useEffect(() => {
    let alive = true;
    api
      .get("/feed?scene=true&sort=newest&limit=12")
      .then(({ data }) => {
        if (!alive) return;
        const list = Array.isArray(data) ? data : [];
        seedReactions(list);
        setScenes(list);
      })
      .catch(() => alive && setScenes([]));
    return () => {
      alive = false;
    };
  }, [seedReactions]);

  if (!scenes || scenes.length === 0) return null;

  return (
    <section data-testid="scene-gallery" className="mb-6">
      <div className="mb-3 flex items-center justify-between">
        <SectionHeading as="h2" kicker="scenes" Icon={Sparkles} iconClass="text-muted-foreground">Recent Scenes</SectionHeading>
        {onOpenScenes && (
          <button
            type="button"
            data-testid="scene-gallery-see-all"
            onClick={onOpenScenes}
            className="flex items-center gap-1 font-fredoka text-detail font-semibold text-primary transition-opacity hover:opacity-70"
          >
            See all <ChevronRight className="icon-sm" />
          </button>
        )}
      </div>

      <div className="-mx-1 flex gap-3 overflow-x-auto px-1 pb-2">
        {scenes.map((item) => (
          <div
            key={item.id}
            role="button"
            tabIndex={0}
            data-testid={`scene-gallery-item-${item.id}`}
            onClick={() => setPopScene(item)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                setPopScene(item);
              }
            }}
            title={`${item.make || ""} ${item.model || ""}`.trim()}
            className="group relative w-36 shrink-0 cursor-pointer overflow-hidden rounded-xl border-2 border-border bg-card transition-transform hover:-translate-y-1 hover:border-primary"
          >
            <div className="relative aspect-square w-full overflow-hidden bg-muted">
              {item.sprite_image && (
                <img
                  src={mediaUrl(item.sprite_image)}
                  alt={`${item.make || ""} ${item.model || ""}`.trim()}
                  loading="lazy"
                  className="h-full w-full object-cover"
                />
              )}
              <SpriteVignette />
            </div>
            <div className="px-2 py-1.5 text-left">
              <p className="truncate font-fredoka text-detail font-bold text-foreground">
                <VehicleTitle make={item.make} model={item.model} />
              </p>
              <button
                type="button"
                data-testid={`scene-gallery-driver-${item.id}`}
                onClick={(e) => {
                  e.stopPropagation();
                  if (item.user_id) navigate(`/u/${item.user_id}`);
                }}
                disabled={!item.user_id}
                className="mt-0.5 flex max-w-full items-center gap-1.5 transition-opacity hover:opacity-70 disabled:cursor-default disabled:opacity-100"
                title={item.user_id ? "View driver profile" : undefined}
              >
                {item.user_picture ? (
                  <img
                    src={mediaUrl(item.user_picture)}
                    alt="driver"
                    className={`h-4 w-4 shrink-0 rounded-full object-cover ${FRAME_CLASS[item.user_avatar_frame] || ""}`}
                  />
                ) : (
                  <span className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[item.user_avatar_frame] || ""}`}>
                    <User className="icon-sm" />
                  </span>
                )}
                <span className="truncate font-nunito text-fine text-muted-foreground">
                  {item.user_name || "A driver"}
                </span>
              </button>
            </div>
          </div>
        ))}
      </div>

      <MediaPopout
        item={popScene}
        open={Boolean(popScene)}
        onClose={() => setPopScene(null)}
      />
    </section>
  );
}
