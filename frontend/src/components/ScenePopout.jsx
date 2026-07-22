import { useNavigate } from "react-router-dom";
import { User } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import SpriteVignette from "@/components/SpriteVignette";

// Sprite popout for scene cards — mirrors the FeedCard image zoom dialog so a
// scene tap opens the same style of overlay. The driver row navigates to the
// creator's public profile.
export default function ScenePopout({ scene, onClose }) {
  const navigate = useNavigate();
  const open = Boolean(scene);
  const name = scene ? `${scene.make || ""} ${scene.model || ""}`.trim() || "Scene" : "";

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent data-testid="scene-popout" className="max-w-2xl p-3">
        {scene && (
          <>
            <DialogHeader>
              <DialogTitle className="font-fredoka">
                {scene.make} <span className="text-primary">{scene.model}</span>
              </DialogTitle>
            </DialogHeader>
            <div className="relative overflow-hidden rounded-xl border-2 border-border bg-muted">
              {scene.sprite_image && (
                <img
                  src={scene.sprite_image}
                  alt={name}
                  data-testid="scene-popout-image"
                  className="max-h-[72vh] w-full object-contain"
                />
              )}
              <SpriteVignette />
            </div>
            <button
              type="button"
              data-testid="scene-popout-driver"
              onClick={() => {
                if (scene.user_id) {
                  onClose();
                  navigate(`/u/${scene.user_id}`);
                }
              }}
              disabled={!scene.user_id}
              className="mt-1 flex items-center gap-2 self-start rounded-full py-1 pr-3 text-left transition-opacity hover:opacity-80 disabled:cursor-default disabled:opacity-100"
              title={scene.user_id ? "View driver profile" : undefined}
            >
              {scene.user_picture ? (
                <img
                  src={scene.user_picture}
                  alt="driver"
                  className="h-7 w-7 shrink-0 rounded-full object-cover"
                />
              ) : (
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
                  <User className="h-4 w-4" />
                </span>
              )}
              <span className="font-fredoka text-sm font-semibold text-foreground">
                {scene.user_name || "A driver"}
              </span>
            </button>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
