import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Wand2, Trash2, Loader2, Sparkles, X, Check } from "lucide-react";
import { toast } from "sonner";
import api, { moderationReject } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import BackgroundPicker from "@/components/BackgroundPicker";
import StylePicker from "@/components/StylePicker";
import RenderProgressOverlay from "@/components/RenderProgressOverlay";
import { FieldError } from "@/components/FieldError";
import { spriteUrls } from "@/lib/spriteUrls";
import { getLastBackground, setLastBackground, setLastStyle } from "@/lib/bgRecents";
import {
  Drawer, DrawerContent, DrawerHeader, DrawerTitle, DrawerDescription, DrawerFooter,
} from "@/components/ui/drawer";

const POLL_MS = 3000;
const MAX_POLLS = 50;

function initialBackground(item) {
  if (item.bg_mode === "scene" && item.bg_setting) {
    return { mode: "scene", setting: item.bg_setting, vibe: item.bg_vibe };
  }
  return { mode: "default" };
}

// Regenerate (with background + a free-text suggestion) or remove a vehicle's
// sprite after scanning, before collecting. Runs on the user's own Gemini key.
// draft: garage render screen — redraws stay private until onDraftSave; onDraftCancel discards.
export default function SpriteControls({ item, onSpriteSaved, onNeedsBilling, draft = false, onDraftSave, onDraftCancel, saving = false }) {
  const urls = spriteUrls(item.id, { draft, regenerate: true });
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [open, setOpen] = useState(false);
  const [bg, setBg] = useState(() => getLastBackground() || initialBackground(item));
  const [style, setStyle] = useState(() => item?.art_style || "pixel_art");
  const [styleRef, setStyleRef] = useState(null);
  const [stylePrompt, setStylePrompt] = useState("");
  const [renderMode, setRenderMode] = useState("faithful");
  const [strength, setStrength] = useState(60);
  const [paletteSource, setPaletteSource] = useState("original");
  const [hint, setHint] = useState("");
  const [err, setErr] = useState(null);
  const [stage, setStage] = useState("preparing");
  const [cancelling, setCancelling] = useState(false);
  const timer = useRef(null);
  const alive = useRef(true);
  useEffect(() => () => { alive.current = false; clearTimeout(timer.current); }, []);
  // Clear a prior rejection once the member edits any of the redraw inputs.
  useEffect(() => { setErr(null); }, [style, stylePrompt, hint]);

  const hasRef = !!styleRef;
  const promptMissing = style === "custom" && !hasRef && !stylePrompt.trim();
  const refScene = hasRef && bg?.mode === "ref_scene";
  const steps = ["preparing", hasRef && "reading_style", refScene && "reading_scene", "painting", "finishing"].filter(Boolean);

  const poll = (n = 0) => {
    timer.current = setTimeout(async () => {
      if (!alive.current) return;
      try {
        const { data } = await api.get(urls.poll);
        if (data.sprite_stage) setStage(data.sprite_stage);
        if (data.sprite_image) {
          setBusy(false);
          toast.success("Your new artwork is ready!");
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
          if (!draft) onSpriteSaved?.(item.id, null, "key_problem");
          return;
        }
        if (data.sprite_status === "failed") {
          setBusy(false);
          toast.error(data.sprite_error || "Couldn't redraw this artwork. Please try again in a moment.");
          if (!draft) onSpriteSaved?.(item.id, null, "skipped");
          return;
        }
      } catch { /* keep polling */ }
      if (n < MAX_POLLS) poll(n + 1);
      else { setBusy(false); toast.error("That's taking longer than usual. Check back in a minute."); }
    }, POLL_MS);
  };

  const regenerate = async () => {
    setOpen(false);
    setStage("preparing");
    setBusy(true);
    setErr(null);
    setLastBackground(bg);
    if (style !== "custom") setLastStyle(style);
    try {
      await api.post(urls.start, {
        background: bg,
        style,
        style_ref: styleRef || undefined,
        style_prompt: stylePrompt.trim() || undefined,
        render_mode: renderMode === "painted" ? "painted" : undefined,
        style_strength: strength !== 60 ? strength : undefined,
        palette_source: (styleRef || stylePrompt.trim()) && paletteSource === "reference" ? "reference" : undefined,
        hint: hint.trim() || null,
      });
      poll();
    } catch (err) {
      setBusy(false);
      const m = moderationReject(err);
      if (m) {
        const text = m.field === "style_prompt" ? (stylePrompt || "")
          : m.field === "hint" ? (hint || "")
          : m.field === "background" ? (bg?.prompt || "")
          : "";
        setErr({ message: m.message, field: m.field, text });
        setOpen(true);
        return;
      }
      const d = err.response?.data?.detail;
      if (d?.code === "own_key_required") {
        toast.error(d.message, {
          action: { label: "Add key", onClick: () => navigate("/settings#ai-key") },
          duration: 8000,
        });
      } else {
        toast.error(typeof d === "string" ? d : d?.message || "Couldn't redraw the artwork. Please try again.");
      }
    }
  };

  const cancelRender = async () => {
    setCancelling(true);
    clearTimeout(timer.current);
    try { await api.post(urls.cancel); } catch { /* best effort */ }
    if (!alive.current) return;
    setCancelling(false);
    setBusy(false);
    toast("Render cancelled.");
  };

  const remove = async () => {
    setRemoving(true);
    try {
      await api.delete(`/garage/${item.id}/sprite`);
      toast.success("Artwork removed — your photo is kept.");
      onSpriteSaved?.(item.id, null, "skipped");
    } catch {
      toast.error("Couldn't remove the artwork. Please try again.");
    } finally {
      setRemoving(false);
    }
  };

  const disabled = busy || removing || saving;
  return (
    <>
      {busy ? (
        <div className="mt-4">
          <RenderProgressOverlay steps={steps} stage={stage} onCancel={cancelRender} cancelling={cancelling} />
        </div>
      ) : (
      <div data-testid="sprite-controls" className="mt-4 flex flex-wrap items-center justify-center gap-3">
        <button
          type="button"
          data-testid="regenerate-sprite-btn"
          onClick={() => { setErr(null); setOpen(true); }}
          disabled={disabled}
          className="btn-ghost-cozy flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-60"
        >
          <Wand2 className="h-4 w-4" />
          Regenerate artwork
        </button>
        {draft ? (
          <>
            <button
              type="button"
              data-testid="draft-cancel-btn"
              onClick={onDraftCancel}
              disabled={disabled}
              className="flex items-center gap-2 rounded-full border-2 border-border px-4 py-2 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:border-destructive hover:text-destructive disabled:opacity-60"
            >
              <X className="h-4 w-4" /> Cancel
            </button>
            <button
              type="button"
              data-testid="draft-save-btn"
              onClick={onDraftSave}
              disabled={disabled}
              className="btn-primary-cozy flex items-center gap-2 px-5 py-2 text-sm disabled:opacity-60"
            >
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />} Save
            </button>
          </>
        ) : (
        <button
          type="button"
          data-testid="remove-sprite-btn"
          onClick={remove}
          disabled={disabled}
          className="flex items-center gap-2 rounded-full border-2 border-border px-4 py-2 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:border-destructive hover:text-destructive disabled:opacity-60"
        >
          {removing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
          Remove artwork
        </button>
        )}
      </div>
      )}

      <Drawer open={open} onOpenChange={setOpen}>
        <DrawerContent data-testid="regenerate-drawer" className="max-h-[90dvh] font-nunito">
          <DrawerHeader className="text-left">
            <DrawerTitle className="flex items-center gap-2 font-fredoka text-xl">
              <Wand2 className="h-5 w-5 text-primary" /> Regenerate artwork
            </DrawerTitle>
            <DrawerDescription className="font-nunito text-sm">
              Pick an art style and background, and if you like, add a suggestion to guide the redraw.
            </DrawerDescription>
          </DrawerHeader>
          <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-2">
            <StylePicker value={style} onChange={setStyle} idPrefix="regen-style" styleRef={styleRef} onStyleRefChange={setStyleRef} stylePrompt={stylePrompt} onStylePromptChange={setStylePrompt} renderMode={renderMode} onRenderModeChange={setRenderMode} strength={strength} onStrengthChange={setStrength} paletteSource={paletteSource} onPaletteSourceChange={setPaletteSource} />
            <div className="mt-6">
              <BackgroundPicker value={bg} onChange={setBg} hasStyleRef={!!styleRef} styleId={style} />
            </div>
            <div className="mt-6">
              <label htmlFor="sprite-hint" className="mb-2 flex items-center gap-2 font-fredoka text-sm font-semibold text-foreground">
                <Sparkles className="h-4 w-4 text-secondary" /> Suggestions for the AI (optional)
              </label>
              <textarea
                id="sprite-hint"
                data-testid="regenerate-hint-input"
                value={hint}
                onChange={(e) => setHint(e.target.value)}
                maxLength={300}
                rows={3}
                placeholder="e.g. make the paint brighter, show it from a lower angle, keep the roof rack…"
                className="w-full resize-y rounded-xl border-2 border-border bg-card p-3 font-nunito text-sm leading-relaxed text-foreground outline-none transition-colors focus:border-primary"
              />
              <p className="mt-1 font-nunito text-xs text-muted-foreground">
                Tweaks the look only — it won't change the identified make or model.
              </p>
            </div>
          </div>
          {err && (
            <div className="px-4 pb-1">
              <FieldError testid="regenerate-error" message={err.message} appeal={{ field: err.field, text: err.text, context: "Artwork style" }} />
            </div>
          )}
          <DrawerFooter className="flex-row gap-3 px-4">
            <button
              type="button"
              data-testid="regenerate-cancel-btn"
              onClick={() => setOpen(false)}
              className="btn-ghost-cozy flex-1 px-4 py-3 text-sm"
            >
              Cancel
            </button>
            <button
              type="button"
              data-testid="regenerate-confirm-btn"
              onClick={regenerate}
              disabled={promptMissing}
              title={promptMissing ? "Name an artist or movement in the box first" : undefined}
              className="btn-primary-cozy flex flex-1 items-center justify-center gap-2 px-4 py-3 text-sm disabled:opacity-60"
            >
              <Wand2 className="h-4 w-4" /> Regenerate
            </button>
          </DrawerFooter>
        </DrawerContent>
      </Drawer>
    </>
  );
}
