import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { toast } from "sonner";
import api from "@/lib/api";
import RenderStep from "@/components/RenderStep";
import { getLastStyle } from "@/lib/bgRecents";
import { spriteUrls } from "@/lib/spriteUrls";
import { openDialog } from "@/lib/openDialog";
import useBackClose from "@/hooks/useBackClose";

// Full-screen render screen opened from the garage info overlay. Renders are a
// private draft until Save; Cancel / Back / Escape discard it.
export default function RenderSheet({ item, onClose, onSpriteSaved }) {
  const urls = spriteUrls(item.id, { draft: true });
  const [result, setResult] = useState({ ...item, sprite_image: null, sprite_status: null });
  const [artStyle, setArtStyle] = useState(item.art_style || getLastStyle());
  const [background, setBackground] = useState({ mode: "default" });
  const [saving, setSaving] = useState(false);
  const leaving = useRef(false);

  useEffect(() => {
    api.delete(urls.discard).catch(() => {}); // clear any draft left from an earlier visit
  }, [urls.discard]);

  const discard = useCallback(() => {
    if (leaving.current) return;
    leaving.current = true;
    api.delete(urls.discard).catch(() => {});
    onClose();
  }, [urls.discard, onClose]);
  useBackClose(true, discard);

  const save = async () => {
    setSaving(true);
    try {
      const { data } = await api.post(urls.save);
      leaving.current = true;
      onSpriteSaved?.(item.id, data.sprite_image, data.art_style);
      toast.success("Artwork saved to your garage");
      onClose();
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : "Couldn't save the artwork. Please try again.");
      setSaving(false);
    }
  };

  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "Escape" || openDialog()) return;
      e.stopImmediatePropagation();
      discard();
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [discard]);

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
          onBack={discard}
          draft
          onDraftSave={save}
          saving={saving}
          onSpriteSaved={(_id, sprite, st = "ok") => setResult((r) => ({ ...r, sprite_image: sprite, sprite_status: st }))}
        />
      </div>
    </div>,
    document.body
  );
}
