import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Wand2, Trash2, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const POLL_MS = 3000;
const MAX_POLLS = 50;

// Regenerate or remove a vehicle's sprite after scanning, before collecting —
// no re-scan needed. Runs on the user's own Gemini key.
export default function SpriteControls({ item, onSpriteSaved, onNeedsBilling }) {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [removing, setRemoving] = useState(false);
  const timer = useRef(null);
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; clearTimeout(timer.current); }, []);

  const poll = (n = 0) => {
    timer.current = setTimeout(async () => {
      if (!alive.current) return;
      try {
        const { data } = await api.get(`/garage/${item.id}`);
        if (data.sprite_image) {
          setBusy(false);
          toast.success("Your new sprite is ready!");
          setUser((u) => (u ? { ...u, sprites_need_billing: false } : u));
          onSpriteSaved?.(item.id, data.sprite_image, "ok");
          return;
        }
        if (data.sprite_status === "needs_billing") {
          setBusy(false);
          setUser((u) => (u ? { ...u, sprites_need_billing: true } : u));
          onNeedsBilling?.();
          return;
        }
        if (data.sprite_status === "key_problem") {
          setBusy(false);
          toast.error(data.sprite_error || "Google didn't accept your Gemini key.", {
            action: { label: "Update key", onClick: () => navigate("/settings#ai-key") },
            duration: 10000,
          });
          onSpriteSaved?.(item.id, null, "key_problem");
          return;
        }
        if (data.sprite_status === "failed") {
          setBusy(false);
          toast.error("Couldn't redraw this sprite. Please try again in a moment.");
          onSpriteSaved?.(item.id, null, "skipped");
          return;
        }
      } catch { /* keep polling */ }
      if (n < MAX_POLLS) poll(n + 1);
      else { setBusy(false); toast.error("That's taking longer than usual. Check back in a minute."); }
    }, POLL_MS);
  };

  const regenerate = async () => {
    setBusy(true);
    try {
      await api.post(`/garage/${item.id}/sprite?regenerate=true`);
      poll();
    } catch (err) {
      setBusy(false);
      const d = err.response?.data?.detail;
      if (d?.code === "own_key_required") {
        toast.error(d.message, {
          action: { label: "Add key", onClick: () => navigate("/settings#ai-key") },
          duration: 8000,
        });
      } else {
        toast.error(typeof d === "string" ? d : d?.message || "Couldn't redraw the sprite. Please try again.");
      }
    }
  };

  const remove = async () => {
    setRemoving(true);
    try {
      await api.delete(`/garage/${item.id}/sprite`);
      toast.success("Sprite removed — your photo is kept.");
      onSpriteSaved?.(item.id, null, "skipped");
    } catch {
      toast.error("Couldn't remove the sprite. Please try again.");
    } finally {
      setRemoving(false);
    }
  };

  const disabled = busy || removing;
  return (
    <div data-testid="sprite-controls" className="mt-4 flex flex-wrap items-center justify-center gap-3">
      <button
        type="button"
        data-testid="regenerate-sprite-btn"
        onClick={regenerate}
        disabled={disabled}
        className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60"
      >
        {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
        {busy ? "Regenerating…" : "Regenerate sprite"}
      </button>
      <button
        type="button"
        data-testid="remove-sprite-btn"
        onClick={remove}
        disabled={disabled}
        className="flex items-center gap-2 rounded-full border-2 border-border px-4 py-2 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:border-destructive hover:text-destructive disabled:opacity-60"
      >
        {removing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
        Remove sprite
      </button>
    </div>
  );
}
