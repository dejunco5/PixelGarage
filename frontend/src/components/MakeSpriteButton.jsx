import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Wand2, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api, { moderationReject } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import RenderProgressOverlay from "@/components/RenderProgressOverlay";
import { FieldError } from "@/components/FieldError";
import { spriteUrls } from "@/lib/spriteUrls";

const POLL_MS = 3000;
const MAX_POLLS = 50;

// "Render artwork" for a saved photo-only vehicle (runs on the user's own key).
// Optionally renders in a chosen style/background (two-step flow's render step).
export default function MakeSpriteButton({
  item, onSpriteSaved, onNeedsBilling, onBusyChange,
  style, background, styleRef, stylePrompt, renderMode, strength, paletteSource, label, busyLabel, className, testid,
  draft = false,
}) {
  const urls = spriteUrls(item.id, { draft });
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(item.sprite_status === "generating");
  const [stage, setStage] = useState(item.sprite_stage || "preparing");
  const [cancelling, setCancelling] = useState(false);
  const [err, setErr] = useState(null);
  const timer = useRef(null);
  const alive = useRef(true);

  // Which progress steps apply to THIS render (mirrors the backend pipeline):
  // the reference-reading steps only exist when a style reference / reference
  // scene are actually used.
  const hasRef = !!styleRef;
  const promptMissing = style === "custom" && !hasRef && !(stylePrompt && stylePrompt.trim());
  const refScene = (hasRef && background?.mode === "ref_scene") || (renderMode === "painted" && background?.mode === "photo");
  const steps = [
    "preparing",
    hasRef && "reading_style",
    refScene && "reading_scene",
    "painting",
    "finishing",
  ].filter(Boolean);

  useEffect(() => () => { alive.current = false; clearTimeout(timer.current); }, []);

  useEffect(() => { onBusyChange?.(busy); }, [busy]); // eslint-disable-line react-hooks/exhaustive-deps

  // Clear a prior rejection once the member edits the style directive.
  useEffect(() => { setErr(null); }, [style, stylePrompt]);

  const poll = (n = 0) => {
    timer.current = setTimeout(async () => {
      if (!alive.current) return;
      try {
        const { data } = await api.get(urls.poll);
        if (data.sprite_stage) setStage(data.sprite_stage);
        if (data.sprite_image) {
          setBusy(false);
          toast.success("Your art is ready!");
          setUser((u) => (u ? { ...u, sprites_need_billing: false } : u));
          onSpriteSaved?.(item.id, data.sprite_image);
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
          return;
        }
        if (data.sprite_status === "failed") {
          setBusy(false);
          toast.error(data.sprite_error || "Couldn't draw this artwork. Please try again in a moment.");
          return;
        }
      } catch {
        /* keep polling */
      }
      if (n < MAX_POLLS) poll(n + 1);
      else { setBusy(false); toast.error("That's taking longer than usual. Check back in a minute."); }
    }, POLL_MS);
  };

  useEffect(() => {
    if (item.sprite_status === "generating") poll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item.id]);

  const start = async () => {
    setStage("preparing");
    setBusy(true);
    setErr(null);
    try {
      const body = {};
      if (styleRef) body.style_ref = styleRef;
      else if (style) body.style = style;
      if (stylePrompt && stylePrompt.trim()) body.style_prompt = stylePrompt.trim();
      if (renderMode === "painted") body.render_mode = "painted";
      if (typeof strength === "number" && strength !== 60) body.style_strength = strength;
      if ((styleRef || (stylePrompt && stylePrompt.trim())) && paletteSource === "reference") body.palette_source = "reference";
      if (background && (background.mode !== "default" || (background.finish && background.finish !== "none"))) {
        body.background = background;
      }
      await api.post(urls.start, Object.keys(body).length ? body : undefined);
      poll();
    } catch (err) {
      setBusy(false);
      const m = moderationReject(err);
      if (m) {
        const text = m.field === "style_prompt" ? (stylePrompt || "")
          : m.field === "background" ? (background?.prompt || "")
          : "";
        setErr({ message: m.message, field: m.field, text });
        return;
      }
      const d = err.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Couldn't start the art. Please try again.");
    }
  };

  const cancel = async () => {
    setCancelling(true);
    clearTimeout(timer.current);
    try {
      await api.post(urls.cancel);
    } catch { /* best effort */ }
    if (!alive.current) return;
    setCancelling(false);
    setBusy(false);
    toast("Render cancelled.");
  };

  if (busy) {
    return (
      <RenderProgressOverlay
        steps={steps}
        stage={stage}
        onCancel={cancel}
        cancelling={cancelling}
      />
    );
  }

  return (
    <>
      <button
        data-testid={testid || "info-make-sprite-btn"}
        onClick={start}
        disabled={busy || promptMissing}
        title={promptMissing ? "Name an artist or movement in the box first" : undefined}
        className={className || "flex items-center gap-1.5 rounded-full border-2 border-b-4 border-primary/60 bg-primary px-4 py-1.5 font-fredoka text-xs font-semibold text-primary-foreground transition-transform duration-150 hover:brightness-105 active:translate-y-1 active:border-b-2 disabled:opacity-70"}
      >
        {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
        {busy ? (busyLabel || "Rendering your artwork…") : (label || "Render artwork")}
      </button>
      <FieldError testid="make-sprite-error" message={err?.message} appeal={err ? { field: err.field, text: err.text, context: "Artwork style" } : undefined} />
    </>
  );
}
