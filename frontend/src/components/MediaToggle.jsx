import { Image as ImageIcon, Boxes } from "lucide-react";

// Segmented toggle between original photo and generated sprite.
export default function MediaToggle({ mode, setMode }) {
  const opt = (val, label, Icon) => (
    <button
      data-testid={`media-toggle-${val}`}
      onClick={() => setMode(val)}
      className={`flex items-center gap-2 px-4 py-2 ${
        mode === val ? "btn-primary-cozy" : "btn-ghost-cozy"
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
