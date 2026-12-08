import { Image as ImageIcon, Boxes } from "lucide-react";

// Compact per-card segmented toggle between the original photo and the sprite.
export default function CardMediaToggle({ mode, setMode, testid }) {
  const opt = (val, Icon, label) => (
    <button
      data-testid={`${testid}-${val}`}
      onClick={(e) => {
        e.stopPropagation();
        setMode(val);
      }}
      title={label}
      className={`flex h-7 items-center gap-1 rounded-full px-2.5 font-fredoka text-xs font-semibold transition-colors duration-150 ${
        mode === val
          ? "bg-primary text-primary-foreground"
          : "text-foreground hover:bg-muted"
      }`}
    >
      <Icon className="h-3.5 w-3.5" /> {label}
    </button>
  );

  return (
    <div
      data-testid={testid}
      className="flex items-center gap-0.5 rounded-full border-2 border-border bg-card/90 p-0.5 backdrop-blur-sm"
    >
      {opt("sprite", Boxes, "Artwork")}
      {opt("photo", ImageIcon, "Photo")}
    </div>
  );
}
