import { Image as ImageIcon, Boxes } from "lucide-react";

// Compact round flip button between the artwork and the original photo.
// Shows the icon of the view you'd switch TO.
export default function CardMediaToggle({ mode, setMode, testid }) {
  const showingArt = mode === "sprite";
  const next = showingArt ? "photo" : "sprite";
  const label = showingArt ? "Show photo" : "Show artwork";
  const Icon = showingArt ? ImageIcon : Boxes;
  return (
    <button
      type="button"
      data-testid={testid}
      data-mode={mode}
      aria-label={label}
      title={label}
      onClick={(e) => {
        e.stopPropagation();
        setMode(next);
      }}
      onKeyDown={(e) => e.stopPropagation()}
      className="btn-ghost-cozy btn-icon-sm"
    >
      <Icon className="icon-md" />
    </button>
  );
}
