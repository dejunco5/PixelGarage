import { useState, useRef, useEffect } from "react";
import { toast } from "sonner";
import { Share2, Download, Loader2 } from "lucide-react";
import { ShareMenuItem } from "@/components/ShareOptions";

// Shares a single image (a photo or artwork). On devices that support it, opens
// the native share sheet with the image file (which itself offers "Save Image");
// otherwise falls back to a small menu with a Download option. `src` may be a
// remote URL or a data URL.
export default function ShareImageButton({
  src,
  filename = "art-garage.png",
  name = "my vehicle",
  label = "Share",
  testid = "share-image-btn",
  className = "flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70",
  iconClassName = "h-4 w-4",
}) {
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  const wrapRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e) => { if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  const fetchBlob = async () => (await (await fetch(src)).blob());

  const download = async () => {
    setOpen(false);
    try {
      const blob = await fetchBlob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Couldn't download the image.");
    }
  };

  const onShareClick = async () => {
    if (busy) return;
    setBusy(true);
    try {
      if (navigator.share && navigator.canShare) {
        try {
          const blob = await fetchBlob();
          const file = new File([blob], filename, { type: blob.type || "image/png" });
          if (navigator.canShare({ files: [file] })) {
            await navigator.share({
              files: [file],
              title: `${name} · Art Garage`,
              text: `Check out my ${name} on Art Garage!`,
            });
            return;
          }
        } catch (err) {
          if (err?.name === "AbortError") return; // user dismissed → handled
        }
      }
      setOpen(true); // desktop / no file-share → menu with Download
    } finally {
      setBusy(false);
    }
  };

  return (
    <div ref={wrapRef} className="relative inline-block">
      <button data-testid={testid} onClick={onShareClick} disabled={busy} className={className}>
        {busy ? <Loader2 className={`${iconClassName} animate-spin`} /> : <Share2 className={iconClassName} />} {label}
      </button>
      {open && (
        <div
          data-testid={`${testid}-menu`}
          className="absolute right-0 z-50 mt-2 w-48 overflow-hidden rounded-xl border-2 border-border bg-card p-1 shadow-xl"
        >
          <ShareMenuItem onClick={download} icon={Download} tid={`${testid}-download`}>
            Download image
          </ShareMenuItem>
        </div>
      )}
    </div>
  );
}
