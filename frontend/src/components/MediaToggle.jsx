import { Image as ImageIcon, Boxes } from "lucide-react";

// Segmented toggle between original photo and generated sprite.
export default function MediaToggle({ mode, setMode }) {
  const opt = (val, label, Icon) => (
    <button
      data-testid={`media-toggle-${val}`}
      onClick={() => setMode(val)}
      className={`flex items-center gap-2 px-4 py-2 font-mono text-xs uppercase tracking-[0.12em] border transition-colors duration-150 ${
        mode === val
          ? "border-cyan-400 bg-cyan-400 text-black"
          : "border-cyan-400/30 text-cyan-400 hover:border-cyan-400"
      }`}
    >
      <Icon className="h-4 w-4" />
      {label}
    </button>
  );
  return (
    <div className="flex gap-2">
      {opt("sprite", "Sprite", Boxes)}
      {opt("photo", "Photo", ImageIcon)}
    </div>
  );
}
