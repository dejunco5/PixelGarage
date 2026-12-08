import { Check } from "lucide-react";

// Art styles the member can render a vehicle in. IDs MUST match the backend
// registry in services/styles.py. Pixel Art is the default/original style.
export const ART_STYLES = [
  { id: "pixel_art", label: "Pixel Art", swatch: "linear-gradient(135deg,#8b5cf6,#ec4899)" },
  { id: "watercolour", label: "Watercolour", swatch: "linear-gradient(135deg,#7dd3fc,#fbcfe8,#fde68a)" },
  { id: "comic_ink", label: "Comic Ink", swatch: "linear-gradient(135deg,#111827 40%,#f59e0b)" },
  { id: "oil_painting", label: "Oil Painting", swatch: "linear-gradient(135deg,#7c2d12,#eab308,#1e3a8a)" },
  { id: "synthwave", label: "Neon Synthwave", swatch: "linear-gradient(135deg,#2b0c54,#ff2db0,#06b6d4)" },
];

// Compact inline chips for choosing the art style (used on the scan screen and
// in the regenerate drawer).
export default function StylePicker({ value, onChange, idPrefix = "style" }) {
  const active = value || "pixel_art";
  return (
    <div data-testid="style-picker">
      <p className="mb-2 font-vt323 text-[13px] uppercase tracking-widest text-muted-foreground">Art style</p>
      <div className="flex flex-wrap gap-2">
        {ART_STYLES.map((s) => {
          const on = active === s.id;
          return (
            <button
              key={s.id}
              type="button"
              data-testid={`${idPrefix}-${s.id}`}
              aria-pressed={on}
              onClick={() => onChange(s.id)}
              className={`flex items-center gap-2 rounded-xl border-2 border-b-4 px-3 py-2 font-fredoka text-xs font-semibold transition-transform active:translate-y-0.5 active:border-b-2 ${
                on ? "border-primary bg-primary/10 text-foreground" : "border-border bg-card text-muted-foreground hover:bg-muted"
              }`}
            >
              <span className="h-5 w-5 shrink-0 rounded-md border border-border" style={{ background: s.swatch }} />
              {s.label}
              {on && <Check className="h-3.5 w-3.5 text-primary" />}
            </button>
          );
        })}
      </div>
    </div>
  );
}
