import { FRAME_CLASS } from "@/lib/frames";
import useFlipClass from "@/lib/useFlipClass";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { User } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import ArtStyleTag from "@/components/ArtStyleTag";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import SpriteVignette from "@/components/SpriteVignette";
import CardMediaToggle from "@/components/CardMediaToggle";
import ReactionBar from "@/components/ReactionBar";
import CommentsSection from "@/components/CommentsSection";

// Unified media popout for vehicle/scene sprites. Shows the zoomed image (with
// a photo/sprite toggle when both exist), the driver's avatar + name (tap ->
// public profile), and an inline reaction bar so drivers can heart without
// leaving the feed/showcase. Shared by FeedCard, SceneGallery and SceneShowcase.
export default function MediaPopout({ item, open, onClose, mode: modeProp, setMode: setModeProp }) {
  const navigate = useNavigate();
  const hasSprite = Boolean(item?.sprite_image);
  const hasPhoto = Boolean(item?.original_image);
  const [override, setOverride] = useState(null);
  const mode = modeProp ?? override ?? (hasSprite ? "sprite" : "photo");
  const setMode = setModeProp ?? setOverride;

  const name = item ? `${item.make || ""} ${item.model || ""}`.trim() || "Vehicle" : "";
  const img = mediaUrl(mode === "sprite" && hasSprite ? item?.sprite_image : item?.original_image);
  const flipCls = useFlipClass(mode);

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent
        onClick={(e) => e.stopPropagation()}
        data-testid="media-popout"
        className="max-h-[92vh] max-w-2xl overflow-y-auto p-3"
      >
        {item && (
          <>
            <DialogHeader>
              <DialogTitle className="font-fredoka">
                {item.make} <span className="text-primary">{item.model}</span>
              </DialogTitle>
            </DialogHeader>
            <div className="relative overflow-hidden rounded-xl border-2 border-border bg-muted">
              {img && (
                <img
                  key={mode}
                  src={img}
                  alt={name}
                  data-testid="media-popout-image"
                  className={`max-h-[60vh] w-full object-contain ${flipCls}`}
                />
              )}
              {mode === "sprite" && hasSprite && <SpriteVignette />}
              {mode === "sprite" && hasSprite && (
                <div className="absolute bottom-3 left-3"><ArtStyleTag item={item} testid="media-popout-style" /></div>
              )}
              {hasSprite && hasPhoto && (
                <div className="absolute left-3 top-3">
                  <CardMediaToggle mode={mode} setMode={setMode} testid="media-popout-toggle" />
                </div>
              )}
            </div>
            <div className="flex items-center justify-between gap-3">
              <button
                type="button"
                data-testid="media-popout-driver"
                onClick={() => {
                  if (item.user_id) {
                    onClose();
                    navigate(`/u/${item.user_id}`);
                  }
                }}
                disabled={!item.user_id}
                className="flex min-w-0 items-center gap-2 text-left transition-opacity hover:opacity-80 disabled:cursor-default disabled:opacity-100"
                title={item.user_id ? "View driver profile" : undefined}
              >
                {item.user_picture ? (
                  <img
                    src={mediaUrl(item.user_picture)}
                    alt="driver"
                    className={`h-7 w-7 shrink-0 rounded-full object-cover ${FRAME_CLASS[item.user_avatar_frame] || ""}`}
                  />
                ) : (
                  <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[item.user_avatar_frame] || ""}`}>
                    <User className="h-4 w-4" />
                  </span>
                )}
                <span className="truncate font-fredoka text-sm font-semibold text-foreground">
                  {item.user_name || "A driver"}
                </span>
              </button>
              <ReactionBar
                targetType="vehicle"
                targetId={item.id}
                counts={item.reactions}
                myReaction={item.my_reaction}
                ownerId={item.user_id}
                testidPrefix={`media-popout-${item.id}`}
              />
            </div>
            <CommentsSection targetType="vehicle" targetId={item.id} className="mt-2 border-t-2 border-dashed border-border px-1 pt-4" />
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
