import { ART_STYLES } from "@/components/StylePicker";

const STYLE_MAP = Object.fromEntries(ART_STYLES.map((s) => [s.id, s]));

// Small chip showing which art style a vehicle's artwork was rendered in.
// Renders nothing for photo-only spots (no artwork) or unknown styles.
export default function ArtStyleTag({ item, className = "", testid }) {
  const s = STYLE_MAP[item?.art_style];
  if (!s || !item?.sprite_image) return null;
  return (
    <span
      data-testid={testid}
      className={`inline-flex w-fit items-center gap-1.5 rounded-full border-2 border-border bg-card px-2 py-0.5 font-fredoka text-[10px] font-semibold uppercase tracking-wide text-foreground ${className}`}
    >
      <span className="h-2.5 w-2.5 rounded-full" style={{ background: s.swatch }} />
      {s.label}
    </span>
  );
}
