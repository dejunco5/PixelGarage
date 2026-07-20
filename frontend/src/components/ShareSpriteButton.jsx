import { useState, useRef, useEffect } from "react";
import { toast } from "sonner";
import { Share2, Download, Loader2 } from "lucide-react";
import api from "@/lib/api";
import ShareOptions, { ShareMenuItem } from "@/components/ShareOptions";

const ORIGIN = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/$/, "");

async function tryNativeImageShare(polaroidUrl, name) {
  if (!navigator.share || !navigator.canShare) return false;
  try {
    const resp = await fetch(polaroidUrl);
    if (!resp.ok) return false;
    const blob = await resp.blob();
    const file = new File([blob], "pixelgarage.png", { type: "image/png" });
    if (!navigator.canShare({ files: [file] })) return false;
    await navigator.share({
      files: [file],
      title: `${name} · PixelGarage`,
      text: `Check out my ${name} pixel sprite on PixelGarage!`,
    });
    return true;
  } catch (err) {
    if (err?.name === "AbortError") return true; // user dismissed → treat as handled
    return false;
  }
}

// A share control that shares the branded Polaroid of a sprite: native share
// sheet (with the image file) on mobile, the unified share menu on desktop.
export function ShareSpriteButton({
  recordId, make, model, noBg = false,
  className = "flex items-center gap-2 font-fredoka text-sm font-semibold text-primary transition-opacity hover:opacity-70",
  label = "Share sprite",
  iconClassName = "h-4 w-4",
  testid = "share-sprite-btn",
}) {
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  const linksRef = useRef(null);
  const wrapRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e) => { if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  // The share snap depends on the background toggle — bust the cached link so a
  // fresh mint (and fresh Polaroid) is produced whenever it changes.
  useEffect(() => { linksRef.current = null; }, [noBg]);

  const name = [make, model].filter(Boolean).join(" ") || "my vehicle";

  const mint = async () => {
    if (linksRef.current) return linksRef.current;
    const { data } = await api.post(`/garage/${recordId}/share`, { no_bg: noBg });
    const bust = data.no_bg ? "0" : "1";
    linksRef.current = {
      pageUrl: data.page_url,
      polaroidUrl: `${ORIGIN}/api/s/${data.share_id}/polaroid.png?bg=${bust}`,
    };
    return linksRef.current;
  };

  const onShareClick = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const l = await mint();
      const shared = await tryNativeImageShare(l.polaroidUrl, name);
      if (!shared) setOpen(true); // desktop / no file-share support → menu
    } catch (err) {
      if (!(err?.response?.status === 403 && err?.response?.data?.code === "demo_readonly")) {
        toast.error("Couldn't create a share link. Please try again.");
      }
    } finally {
      setBusy(false);
    }
  };

  const downloadPolaroid = async () => {
    setOpen(false);
    try {
      const resp = await fetch(linksRef.current.polaroidUrl);
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `PixelGarage-${name.replace(/\s+/g, "-")}.png`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Couldn't download the image.");
    }
  };

  return (
    <div ref={wrapRef} className="relative inline-block">
      <button data-testid={testid} onClick={onShareClick} disabled={busy} className={className}>
        {busy ? <Loader2 className={`${iconClassName} animate-spin`} /> : <Share2 className={iconClassName} />} {label}
      </button>
      {open && linksRef.current && (
        <div
          data-testid="share-sprite-menu"
          className="absolute right-0 z-50 mt-2 w-56 overflow-hidden rounded-xl border-2 border-border bg-card p-1 shadow-xl"
        >
          <ShareOptions
            url={linksRef.current.pageUrl}
            text={`Check out my ${name} pixel sprite on PixelGarage!`}
            extraItems={
              <ShareMenuItem onClick={downloadPolaroid} icon={Download} tid="share-download-polaroid">
                Download Snap
              </ShareMenuItem>
            }
            onAfter={() => setOpen(false)}
          />
        </div>
      )}
    </div>
  );
}

export default ShareSpriteButton;
