import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import RenderStep from "@/components/RenderStep";
import { getLastStyle } from "@/lib/bgRecents";

// Full-screen render screen opened from the garage info overlay (same step as after a scan).
export default function RenderSheet({ item, onClose, onSpriteSaved }) {
  const [result, setResult] = useState(item);
  const [artStyle, setArtStyle] = useState(item.art_style || getLastStyle());
  const [background, setBackground] = useState({ mode: "default" });

  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      e.stopImmediatePropagation();
      onClose();
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [onClose]);

  return createPortal(
    <div
      data-testid="info-render-sheet"
      data-no-ptr
      className="fixed inset-0 z-[2300] overflow-y-auto overflow-x-hidden bg-background animate-in fade-in slide-in-from-bottom-4 duration-200"
    >
      <div className="mx-auto max-w-5xl px-5 pb-12 pt-8 sm:px-8">
        <RenderStep
          result={result}
          artStyle={artStyle}
          setArtStyle={setArtStyle}
          background={background}
          setBackground={setBackground}
          onBack={onClose}
          onSpriteSaved={(id, sprite, st = "ok") => {
            setResult((r) => ({ ...r, sprite_image: sprite, sprite_status: st }));
            if (sprite) onSpriteSaved?.(id, sprite);
          }}
        />
      </div>
    </div>,
    document.body
  );
}
