import { useEffect, useRef, useState } from "react";
import api from "@/lib/api";
import { ChallengeTag, ChallengeDot } from "@/components/WeeklyChallenge";
import { Check, X, ImagePlus, ImageUp, Type } from "lucide-react";

// Artwork styles the member can render a vehicle in. IDs MUST match the backend
// registry in services/styles.py. Pixel Art is the default/original style.
// `custom` is the "upload your own reference" option (rendered as a special tile).
export const ART_STYLES = [
  { id: "pixel_art", label: "Pixel Art" },
  { id: "low_poly", label: "Low-Poly 3D" },
  { id: "synthwave", label: "Neon Synthwave" },
  { id: "watercolour", label: "Watercolour" },
  { id: "oil_painting", label: "Oil Painting" },
  { id: "travel_poster", label: "Travel Poster" },
  { id: "graffiti", label: "Graffiti" },
  { id: "pencil_sketch", label: "Pencil Sketch" },
  { id: "comic_ink", label: "Comic Ink" },
  { id: "sunday_funnies", label: "Sunday Funnies" },
  { id: "tattoo_flash", label: "Tattoo Flash" },
  { id: "pop_art", label: "Pop Art" },
  { id: "woodcut_print", label: "Woodcut Print" },
  { id: "vintage_brochure", label: "Vintage Brochure" },
  { id: "papercraft", label: "Papercraft" },
  { id: "stained_glass", label: "Stained Glass" },
  { id: "embroidered_patch", label: "Embroidered Patch" },
  { id: "claymation", label: "Claymation" },
  { id: "brick_build", label: "Brick Build" },
  { id: "diecast_toy", label: "Diecast Toy" },
  { id: "wood_burn", label: "Wood Burn" },
  { id: "scrimshaw", label: "Scrimshaw" },
  { id: "stone_relief", label: "Stone Relief" },
  { id: "blueprint", label: "Blueprint" },
  { id: "technical_cutaway", label: "Technical Cutaway" },
  { id: "exploded_view", label: "Exploded View" },
  { id: "xray_view", label: "X-Ray View" },
  { id: "patent_drawing", label: "Patent Drawing" },
  { id: "custom", label: "Custom", custom: true },
];

// The style groups, in picker order. MUST mirror STYLE_GROUPS in services/styles.py.
export const STYLE_GROUPS = [
  { id: "digital", label: "Digital", looks: ["pixel_art", "low_poly", "synthwave"] },
  { id: "painted", label: "Painted", looks: ["watercolour", "oil_painting", "travel_poster", "graffiti"] },
  { id: "drawn_inked", label: "Drawn & Inked", looks: ["pencil_sketch", "comic_ink", "sunday_funnies", "tattoo_flash"] },
  { id: "print", label: "Print", looks: ["pop_art", "woodcut_print", "vintage_brochure"] },
  { id: "crafted", label: "Crafted", looks: ["papercraft", "stained_glass", "embroidered_patch"] },
  { id: "toys_models", label: "Toys & Models", looks: ["claymation", "brick_build", "diecast_toy"] },
  { id: "carved_etched", label: "Carved & Etched", looks: ["wood_burn", "scrimshaw", "stone_relief"] },
  { id: "technical", label: "Technical", looks: ["blueprint", "technical_cutaway", "exploded_view", "xray_view", "patent_drawing"] },
  { id: "custom", label: "Custom", looks: ["custom"] },
];
const STYLE_BY_ID = Object.fromEntries(ART_STYLES.map((s) => [s.id, s]));
const GROUP_OF = Object.fromEntries(STYLE_GROUPS.flatMap((g) => g.looks.map((id) => [id, g.id])));
ART_STYLES.forEach((s) => { s.group = GROUP_OF[s.id]; });
export const groupOf = (id) => GROUP_OF[id];
// Number of preset looks (everything except Custom), for copy such as "28 looks".
export const LOOK_COUNT = ART_STYLES.filter((s) => !s.custom).length;

// Options for garage / feed style filters: each group (all its looks) followed by its looks.
export const FILTER_STYLES = STYLE_GROUPS.flatMap((g) =>
  g.looks.length > 1 ? [{ id: g.id, label: g.label, looks: g.looks }, ...g.looks.map((id) => STYLE_BY_ID[id])] : [STYLE_BY_ID[g.looks[0]]]);

// Artwork count for a filter option (a group sums its looks).
export const styleCount = (counts, id) => {
  const g = STYLE_GROUPS.find((x) => x.id === id && x.looks.length > 1);
  return g ? g.looks.reduce((n, t) => n + (counts?.[t] || 0), 0) : counts?.[id] || 0;
};

// This week's featured look when a Weekly Challenge style week is active (fetched once per page load).
let challengeLookReq = null;
function useChallengeLook() {
  const [look, setLook] = useState(null);
  useEffect(() => {
    let alive = true;
    challengeLookReq = challengeLookReq || api.get("/community/challenge/look").then((r) => r.data?.style || null).catch(() => null);
    challengeLookReq.then((s) => alive && setLook(s));
    return () => { alive = false; };
  }, []);
  return look;
}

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
  const [customOpen, setCustomOpen] = useState(false);
  const [showPrompt, setShowPrompt] = useState(promptSet);
  const [showRef, setShowRef] = useState(!!styleRef);
  const customRef = active === "custom" && (showRef || !!styleRef);
  const customPrompt = active === "custom" && showPrompt && !styleRef;
  const challengeLook = useChallengeLook();
  const activeGroup = groupOf(active);
  const customRow = active === "custom" || customOpen;
  const openGroup = STYLE_GROUPS.find((g) => g.id === activeGroup && g.looks.length > 1);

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
      <p className="mb-2 font-data text-body text-muted-foreground">Artwork style</p>
      <div className="flex flex-wrap gap-2">
        {STYLE_GROUPS.filter((g) => g.id !== "custom").map((g) => {
          const on = activeGroup === g.id && !customRow;
          return (
            <button
              key={g.id}
              type="button"
              data-testid={`${idPrefix}-${g.id}`}
              aria-pressed={on}
              onClick={() => {
                if (on) return;
                setCustomOpen(false);
                onChange(g.looks[0]); onStyleRefChange?.(null); onStylePromptChange?.(""); setShowPrompt(false); setShowRef(false);
              }}
              className={`pill-cozy${on ? " is-on" : ""}`}
            >
              {g.label}
              {groupOf(challengeLook) === g.id && (
                <ChallengeDot testId={`${idPrefix}-challenge-dot`} />
              )}
              {on && <Check className="icon-sm" />}
            </button>
          );
        })}

        {(allowCustom || allowPrompt) && (
          <button
            type="button"
            data-testid={`${idPrefix}-group-custom`}
            aria-pressed={customRow}
            onClick={() => setCustomOpen(true)}
            className={`pill-cozy${customRow ? " is-on" : ""}`}
          >
            Custom
            {customRow && <Check className="icon-sm" />}
          </button>
        )}
      </div>

      {customRow && (
        <div data-testid={`${idPrefix}-custom-looks`} className="mt-2 flex flex-wrap gap-1.5 rounded-xl border-2 border-dashed border-border bg-muted/30 p-2">
          <span className="w-full font-data text-fine text-muted-foreground">Custom look</span>
            {allowCustom && (
              <button
                type="button"
                data-testid={`${idPrefix}-custom`}
                aria-pressed={customRef}
                onClick={() => {
                  if (customRef) {
                    setShowRef(false);
                    setCustomOpen(false);
                    onStyleRefChange(null);
                    onChange("pixel_art");
                  } else {
                    onStylePromptChange?.("");
                    setShowPrompt(false);
                    setShowRef(true);
                    onChange("custom");
                  }
                }}
                className={`pill-cozy${customRef ? " is-on" : ""}`}
              >
                <ImagePlus className="icon-sm" /> Reference artwork
                {customRef && <Check className="icon-sm" />}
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
                    setCustomOpen(false);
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
                className={`pill-cozy${customPrompt ? " is-on" : ""}`}
              >
                <Type className="icon-sm" /> Custom
                {customPrompt && <Check className="icon-sm" />}
              </button>
            )}
        </div>
      )}

      {openGroup && !customRow && (
        <div data-testid={`${idPrefix}-${openGroup.id}-looks`} className="mt-2 flex flex-wrap gap-1.5 rounded-xl border-2 border-dashed border-border bg-muted/30 p-2">
          <span className="w-full font-data text-fine text-muted-foreground">{openGroup.label} look</span>
          {openGroup.looks.map((id) => {
            const on = active === id;
            return (
              <button
                key={id}
                type="button"
                data-testid={`${idPrefix}-${id}`}
                aria-pressed={on}
                onClick={() => onChange(id)}
                className={`pill-cozy${on ? " is-on" : ""}`}
              >
                {STYLE_BY_ID[id].label}
                {challengeLook === id && <ChallengeTag testId={`${idPrefix}-challenge-tag`} />}
                {on && <Check className="icon-sm" />}
              </button>
            );
          })}
        </div>
      )}

      {allowCustom && customRef && !styleRef && (
        <div className="mt-3 space-y-2" data-testid={`${idPrefix}-ref-panel`}>
          <p data-testid="style-ref-info" className="rounded-xl border-2 border-border bg-muted/40 px-3 py-2 font-nunito text-detail leading-snug text-muted-foreground">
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
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-muted text-foreground">
              <ImageUp className="icon-xl" />
            </span>
            <p className="font-fredoka text-body font-semibold text-foreground">Drop, paste, or click</p>
            <p className="font-data text-body text-muted-foreground">JPG · PNG · WEBP</p>
          </div>
        </div>
      )}

      {allowCustom && styleRef && (
        <div data-testid={`${idPrefix}-custom-preview`} className="mt-3 flex items-start gap-3 rounded-xl border-2 border-border bg-muted/40 p-3">
          <img src={styleRef} alt="style reference" className="h-16 w-16 shrink-0 rounded-lg border-2 border-border object-cover" />
          <div className="min-w-0 flex-1">
            <p className="font-fredoka text-detail font-semibold text-foreground">Custom style reference</p>
            <p className="mt-0.5 font-nunito text-detail leading-snug text-muted-foreground">
              The AI copies only the <span className="font-semibold text-foreground">artistic style</span> of this image — never its actual subjects or content.
            </p>
          </div>
          <button
            type="button"
            data-testid={`${idPrefix}-custom-clear`}
            onClick={clearRef}
            aria-label="Remove style reference"
            className="btn-ghost-cozy btn-icon-sm"
          >
            <X className="icon-sm" />
          </button>
        </div>
      )}
      {allowCustom && err && <p className="mt-2 font-nunito text-detail text-destructive">{err}</p>}

      {styleRef && typeof onPaletteSourceChange === "function" && (
        <div className="mt-3" data-testid={`${idPrefix}-palette`}>
          <p className="mb-1.5 font-data text-body text-muted-foreground">Palette</p>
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
                  className={`tap-surface flex-1 rounded-xl border-2 border-b-4 px-3 py-2 text-left transition-transform active:translate-y-0.5 active:border-b-2 ${
                    on ? "border-primary bg-primary/10" : "border-border bg-card hover:bg-muted"
                  }`}
                >
                  <span className="flex items-center gap-1.5 font-fredoka text-detail font-semibold text-foreground">
                    {pp.label}
                    {on && <Check className="icon-sm text-primary" />}
                  </span>
                  <span className="mt-0.5 block font-nunito text-fine leading-snug text-muted-foreground">{pp.hint}</span>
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
            className="w-full rounded-xl border-2 border-border bg-card px-3 py-2 font-nunito text-body text-foreground placeholder:text-muted-foreground/70 focus:border-primary focus:outline-none"
          />
          <p className="mt-1 font-nunito text-fine leading-snug text-muted-foreground">
            Name an artist or movement, or describe an artistic style — the AI renders your vehicle in that look only, never its actual artwork.
          </p>
        </div>
      )}

      {typeof onStrengthChange === "function" && (
        <div className="mt-4" data-testid={`${idPrefix}-strength`}>
          <div className="mb-1.5 flex items-center justify-between">
            <p className="font-data text-body text-muted-foreground">Style strength</p>
            <span className="font-fredoka text-detail font-semibold text-primary" data-testid={`${idPrefix}-strength-value`}>{strengthLabel(strength)}</span>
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
          <div className="mt-1 flex justify-between font-nunito text-fine uppercase tracking-wide text-muted-foreground">
            <span>Subtle</span>
            <span>Bold</span>
          </div>
        </div>
      )}

      {typeof onRenderModeChange === "function" && (
        <div className="mt-4" data-testid={`${idPrefix}-render-mode`}>
          <p className="mb-1.5 font-data text-body text-muted-foreground">Make artwork</p>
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
                  className={`tap-surface flex-1 rounded-xl border-2 border-b-4 px-3 py-2 text-left transition-transform active:translate-y-0.5 active:border-b-2 ${
                    on ? "border-primary bg-primary/10" : "border-border bg-card hover:bg-muted"
                  }`}
                >
                  <span className="flex items-center gap-1.5 font-fredoka text-detail font-semibold text-foreground">
                    {m.label}
                    {on && <Check className="icon-sm text-primary" />}
                  </span>
                  <span className="mt-0.5 block font-nunito text-fine leading-snug text-muted-foreground">{m.hint}</span>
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
