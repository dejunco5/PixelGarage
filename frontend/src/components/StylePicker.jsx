import { useEffect, useRef, useState } from "react";
import { Check, X, ImagePlus, ImageUp, Type } from "lucide-react";

// Art styles the member can render a vehicle in. IDs MUST match the backend
// registry in services/styles.py. Pixel Art is the default/original style.
// `custom` is the "upload your own reference" option (rendered as a special tile).
export const ART_STYLES = [
  { id: "pixel_art", label: "Pixel Art" },
  { id: "watercolour", label: "Watercolour" },
  { id: "comic_ink", label: "Comic Ink" },
  { id: "oil_painting", label: "Oil Painting" },
  { id: "synthwave", label: "Neon Synthwave" },
  { id: "pencil_sketch", label: "Pencil Sketch" },
  { id: "papercraft", label: "Papercraft" },
  { id: "low_poly", label: "Low-Poly 3D" },
  { id: "pop_art", label: "Pop Art" },
  { id: "blueprint", label: "Blueprint", group: "technical" },
  { id: "technical_cutaway", label: "Technical Cutaway", group: "technical" },
  { id: "exploded_view", label: "Exploded View", group: "technical" },
  { id: "xray_view", label: "X-Ray View", group: "technical" },
  { id: "patent_drawing", label: "Patent Drawing", group: "technical" },
  { id: "custom", label: "Custom", custom: true },
];

// The Technical umbrella: one picker tile / one filter covering these looks.
export const TECHNICAL_STYLES = ART_STYLES.filter((s) => s.group === "technical");
export const TECHNICAL_IDS = TECHNICAL_STYLES.map((s) => s.id);
export const isTechnical = (id) => TECHNICAL_IDS.includes(id);

// Preset tiles shown in the picker grid (Technical looks sit behind their own tile).
export const PRESET_STYLES = ART_STYLES.filter((s) => !s.custom && !s.group);

// Options for garage / feed style filters: "Technical" (all looks) followed by each look.
export const FILTER_STYLES = [
  ...ART_STYLES.filter((s) => !s.custom && !s.group),
  { id: "technical", label: "Technical" },
  ...TECHNICAL_STYLES,
  ...ART_STYLES.filter((s) => s.custom),
];

// Artwork count for a filter option (Technical sums its looks).
export const styleCount = (counts, id) =>
  id === "technical" ? TECHNICAL_IDS.reduce((n, t) => n + (counts?.[t] || 0), 0) : counts?.[id] || 0;

const MAX_REF_PX = 768;

// Human label for the 0-100 style-strength slider (mirrors backend buckets).
const strengthLabel = (s) => {
  const v = s ?? 60;
  if (v <= 20) return "Very subtle";
  if (v <= 45) return "Subtle";
  if (v <= 70) return "Balanced";
  if (v <= 90) return "Strong";
  return "Maximum";
};

// Downscale a chosen reference image to a compact JPEG data URL in the browser.
function fileToStyleRef(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = reject;
    reader.onload = () => {
      const img = new Image();
      img.onerror = reject;
      img.onload = () => {
        const scale = Math.min(1, MAX_REF_PX / Math.max(img.width, img.height));
        const w = Math.round(img.width * scale);
        const h = Math.round(img.height * scale);
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        canvas.getContext("2d").drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/jpeg", 0.85));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

// Chips for choosing the art style. When `styleRef`/`onStyleRefChange` are
// provided, a "Custom" tile lets the user upload a reference image whose
// artistic style (only) the AI will mimic.
export default function StylePicker({ value, onChange, idPrefix = "style", styleRef, onStyleRefChange, stylePrompt, onStylePromptChange, renderMode, onRenderModeChange, strength, onStrengthChange, paletteSource, onPaletteSourceChange }) {
  const active = value || "pixel_art";
  const allowCustom = typeof onStyleRefChange === "function";
  const allowPrompt = typeof onStylePromptChange === "function";
  const promptSet = !!(stylePrompt && stylePrompt.trim());
  const fileRef = useRef(null);
  const [err, setErr] = useState("");
  const [showPrompt, setShowPrompt] = useState(promptSet);
  const [showRef, setShowRef] = useState(!!styleRef);
  const customRef = active === "custom" && (showRef || !!styleRef);
  const customPrompt = active === "custom" && showPrompt && !styleRef;

  const loadRefFile = async (file) => {
    if (!file) return;
    if (!file.type.startsWith("image/")) { setErr("Please choose an image file."); return; }
    setErr("");
    try {
      const dataUrl = await fileToStyleRef(file);
      onStyleRefChange(dataUrl);
      onChange("custom");
      setShowPrompt(false);
      setShowRef(true);
    } catch {
      setErr("Couldn't read that image. Try another.");
    }
  };

  const pickFile = (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    loadRefFile(file);
  };

  const onDropRef = (e) => {
    e.preventDefault();
    loadRefFile(e.dataTransfer.files?.[0]);
  };

  const onPasteRef = (e) => {
    const item = [...(e.clipboardData?.items || [])].find((it) => it.type.startsWith("image/"));
    if (!item) return;
    e.preventDefault();
    loadRefFile(item.getAsFile());
  };

  // While the reference upload box is visible, let the member paste an image
  // (Ctrl/Cmd+V) from anywhere — the box can't hold focus because clicking it
  // opens the OS file picker.
  const refBoxOpen = allowCustom && customRef && !styleRef;
  useEffect(() => {
    if (!refBoxOpen) return;
    document.addEventListener("paste", onPasteRef);
    return () => document.removeEventListener("paste", onPasteRef);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refBoxOpen]);

  const clearRef = () => {
    onStyleRefChange(null);
    setErr("");
  };

  return (
    <div data-testid="style-picker">
      <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">Art style</p>
      <div className="flex flex-wrap gap-2">
        {PRESET_STYLES.map((s) => {
          const on = active === s.id;
          return (
            <button
              key={s.id}
              type="button"
              data-testid={`${idPrefix}-${s.id}`}
              aria-pressed={on}
              onClick={() => { onChange(s.id); onStyleRefChange?.(null); onStylePromptChange?.(""); setShowPrompt(false); setShowRef(false); }}
              className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
                on ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
              }`}
            >
              {s.label}
              {on && <Check className="h-3.5 w-3.5 text-primary" />}
            </button>
          );
        })}

        <button
          type="button"
          data-testid={`${idPrefix}-technical`}
          aria-pressed={isTechnical(active)}
          onClick={() => {
            if (isTechnical(active)) return;
            onChange(TECHNICAL_IDS[0]); onStyleRefChange?.(null); onStylePromptChange?.(""); setShowPrompt(false); setShowRef(false);
          }}
          className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
            isTechnical(active) ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
          }`}
        >
          Technical
          {isTechnical(active) && <Check className="h-3.5 w-3.5 text-primary" />}
        </button>

        {allowCustom && (
          <button
            type="button"
            data-testid={`${idPrefix}-custom`}
            aria-pressed={customRef}
            onClick={() => {
              if (customRef) {
                setShowRef(false);
                onStyleRefChange(null);
                onChange("pixel_art");
              } else {
                onStylePromptChange?.("");
                setShowPrompt(false);
                setShowRef(true);
                onChange("custom");
              }
            }}
            className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
              customRef ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <ImagePlus className="h-3.5 w-3.5" /> Reference artwork
            {customRef && <Check className="h-3.5 w-3.5 text-primary" />}
          </button>
        )}

        {allowPrompt && (
          <button
            type="button"
            data-testid={`${idPrefix}-prompt-toggle`}
            aria-pressed={customPrompt}
            onClick={() => {
              if (customPrompt) {
                setShowPrompt(false);
                onStylePromptChange("");
                onChange("pixel_art");
              } else {
                onStyleRefChange?.(null);
                onStylePromptChange("");
                setShowRef(false);
                setShowPrompt(true);
                onChange("custom");
              }
            }}
            className={`flex items-center gap-1.5 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
              customPrompt ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
            }`}
          >
            <Type className="h-3.5 w-3.5" /> Custom
            {customPrompt && <Check className="h-3.5 w-3.5 text-primary" />}
          </button>
        )}
      </div>

      {isTechnical(active) && (
        <div data-testid={`${idPrefix}-technical-looks`} className="mt-2 flex flex-wrap gap-1.5 rounded-xl border-2 border-dashed border-border bg-muted/30 p-2">
          <span className="w-full font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">Technical look</span>
          {TECHNICAL_STYLES.map((s) => {
            const on = active === s.id;
            return (
              <button
                key={s.id}
                type="button"
                data-testid={`${idPrefix}-${s.id}`}
                aria-pressed={on}
                onClick={() => onChange(s.id)}
                className={`flex items-center gap-1 rounded-full border-2 px-3 py-1 font-fredoka text-xs font-semibold transition-colors ${
                  on ? "border-primary bg-primary/15 text-primary" : "border-border bg-card text-muted-foreground hover:bg-muted"
                }`}
              >
                {s.label}
                {on && <Check className="h-3 w-3" />}
              </button>
            );
          })}
        </div>
      )}

      {allowCustom && customRef && !styleRef && (
        <div className="mt-3 space-y-2" data-testid={`${idPrefix}-ref-panel`}>
          <p data-testid="style-ref-info" className="rounded-xl border-2 border-border bg-muted/40 px-3 py-2 font-nunito text-xs leading-snug text-muted-foreground">
            <span className="font-semibold text-foreground">Reference artwork:</span> upload any image and the AI copies only its artistic style — never its actual subjects or content — when rendering your vehicle.
          </p>
          <div
            data-testid={`${idPrefix}-ref-dropzone`}
            role="button"
            tabIndex={0}
            onClick={() => fileRef.current?.click()}
            onDrop={onDropRef}
            onDragOver={(e) => e.preventDefault()}
            onPaste={onPasteRef}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileRef.current?.click(); } }}
            className="flex min-h-[140px] cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-4 border-dashed border-border bg-muted/50 p-6 text-center transition-transform duration-200 hover:-translate-y-0.5 hover:bg-muted focus:border-primary focus:outline-none"
          >
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
              <ImageUp className="h-6 w-6" />
            </span>
            <p className="font-fredoka text-sm font-semibold text-foreground">Drop, paste, or click</p>
            <p className="font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">JPG · PNG · WEBP</p>
          </div>
        </div>
      )}

      {allowCustom && styleRef && (
        <div data-testid={`${idPrefix}-custom-preview`} className="mt-3 flex items-start gap-3 rounded-xl border-2 border-border bg-muted/40 p-3">
          <img src={styleRef} alt="style reference" className="h-16 w-16 shrink-0 rounded-lg border-2 border-border object-cover" />
          <div className="min-w-0 flex-1">
            <p className="font-fredoka text-xs font-semibold text-foreground">Custom style reference</p>
            <p className="mt-0.5 font-nunito text-xs leading-snug text-muted-foreground">
              The AI copies only the <span className="font-semibold text-foreground">artistic style</span> of this image — never its actual subjects or content.
            </p>
          </div>
          <button
            type="button"
            data-testid={`${idPrefix}-custom-clear`}
            onClick={clearRef}
            aria-label="Remove style reference"
            className="shrink-0 rounded-full border-2 border-border p-1 text-muted-foreground transition-colors hover:border-destructive hover:text-destructive"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}
      {allowCustom && err && <p className="mt-2 font-nunito text-xs text-destructive">{err}</p>}

      {styleRef && typeof onPaletteSourceChange === "function" && (
        <div className="mt-3" data-testid={`${idPrefix}-palette`}>
          <p className="mb-1.5 font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">Palette</p>
          <div className="flex gap-2">
            {[
              { id: "original", label: "Keep vehicle's palette", hint: "Vehicle stays its true paint colour" },
              { id: "reference", label: "Use reference palette", hint: "Recolours the vehicle toward the reference image palette" },
            ].map((pp) => {
              const on = (paletteSource || "original") === pp.id;
              return (
                <button
                  key={pp.id}
                  type="button"
                  data-testid={`${idPrefix}-palette-${pp.id}`}
                  aria-pressed={on}
                  onClick={() => onPaletteSourceChange(pp.id)}
                  className={`flex-1 rounded-xl border-2 border-b-4 px-3 py-2 text-left transition-transform active:translate-y-0.5 active:border-b-2 ${
                    on ? "border-primary bg-primary/10" : "border-border bg-card hover:bg-muted"
                  }`}
                >
                  <span className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-foreground">
                    {pp.label}
                    {on && <Check className="h-3.5 w-3.5 text-primary" />}
                  </span>
                  <span className="mt-0.5 block font-nunito text-[11px] leading-snug text-muted-foreground">{pp.hint}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {allowPrompt && showPrompt && (
        <div className="mt-3" data-testid={`${idPrefix}-prompt`}>
          <input
            type="text"
            maxLength={120}
            value={stylePrompt || ""}
            placeholder="e.g. Van Gogh, Art Deco, dreamy pastel"
            data-testid={`${idPrefix}-prompt-input`}
            onChange={(e) => {
              onStylePromptChange(e.target.value);
              onChange("custom");
            }}
            className="w-full rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-sm text-foreground placeholder:text-muted-foreground/70 focus:border-primary focus:outline-none"
          />
          <p className="mt-1 font-nunito text-[11px] leading-snug text-muted-foreground">
            Name an artist or movement, or describe an artistic style — the AI renders your vehicle in that look only, never its actual artwork.
          </p>
        </div>
      )}

      {typeof onStrengthChange === "function" && (
        <div className="mt-4" data-testid={`${idPrefix}-strength`}>
          <div className="mb-1.5 flex items-center justify-between">
            <p className="font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">Style strength</p>
            <span className="font-fredoka text-xs font-semibold text-primary" data-testid={`${idPrefix}-strength-value`}>{strengthLabel(strength)}</span>
          </div>
          <input
            type="range"
            min={0}
            max={100}
            step={5}
            value={strength ?? 60}
            data-testid={`${idPrefix}-strength-slider`}
            onChange={(e) => onStrengthChange(Number(e.target.value))}
            className="w-full accent-primary"
          />
          <div className="mt-1 flex justify-between font-nunito text-[10px] uppercase tracking-wide text-muted-foreground">
            <span>Subtle</span>
            <span>Bold</span>
          </div>
        </div>
      )}

      {typeof onRenderModeChange === "function" && (
        <div className="mt-4" data-testid={`${idPrefix}-render-mode`}>
          <p className="mb-1.5 font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">Render</p>
          <div className="flex gap-2">
            {[
              { id: "faithful", label: "Faithful", hint: "Closely matches your photo" },
              { id: "painted", label: "Fully painted", hint: "Painted from scratch — more artistic" },
            ].map((m) => {
              const on = (renderMode || "faithful") === m.id;
              return (
                <button
                  key={m.id}
                  type="button"
                  data-testid={`${idPrefix}-mode-${m.id}`}
                  aria-pressed={on}
                  onClick={() => onRenderModeChange(m.id)}
                  className={`flex-1 rounded-xl border-2 border-b-4 px-3 py-2 text-left transition-transform active:translate-y-0.5 active:border-b-2 ${
                    on ? "border-primary bg-primary/10" : "border-border bg-card hover:bg-muted"
                  }`}
                >
                  <span className="flex items-center gap-1.5 font-fredoka text-xs font-semibold text-foreground">
                    {m.label}
                    {on && <Check className="h-3.5 w-3.5 text-primary" />}
                  </span>
                  <span className="mt-0.5 block font-nunito text-[11px] leading-snug text-muted-foreground">{m.hint}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {allowCustom && (
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          onChange={pickFile}
          data-testid={`${idPrefix}-custom-input`}
          className="hidden"
        />
      )}
    </div>
  );
}
