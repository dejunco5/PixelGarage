import { useState, useRef, useEffect } from "react";
import { toast } from "sonner";
import { Share2, Link as LinkIcon, Download, Loader2, ExternalLink } from "lucide-react";
import api from "@/lib/api";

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
// sheet (with the image file) on mobile, a small menu on desktop.
export function ShareSpriteButton({
  recordId, make, model,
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

  const name = [make, model].filter(Boolean).join(" ") || "my vehicle";

  const mint = async () => {
    if (linksRef.current) return linksRef.current;
    const { data } = await api.post(`/garage/${recordId}/share`);
    linksRef.current = {
      pageUrl: data.page_url,
      polaroidUrl: `${ORIGIN}/api/s/${data.share_id}/polaroid.png`,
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

  const copyLink = async () => {
    setOpen(false);
    try {
      await navigator.clipboard.writeText(linksRef.current.pageUrl);
      toast.success("Share link copied to clipboard!");
    } catch {
      toast.info(linksRef.current.pageUrl);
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

  const openSocial = (network) => {
    setOpen(false);
    const page = encodeURIComponent(linksRef.current.pageUrl);
    const text = encodeURIComponent(`Check out my ${name} pixel sprite on PixelGarage!`);
    const map = {
      x: `https://twitter.com/intent/tweet?text=${text}&url=${page}`,
      facebook: `https://www.facebook.com/sharer/sharer.php?u=${page}`,
      whatsapp: `https://wa.me/?text=${text}%20${page}`,
    };
    window.open(map[network], "_blank", "noopener,noreferrer");
  };

  const Item = ({ onClick, icon: Icon, children, tid }) => (
    <button
      type="button"
      data-testid={tid}
      onClick={onClick}
      className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left font-nunito text-sm text-foreground transition-colors hover:bg-muted"
    >
      <Icon className="h-4 w-4 text-primary" /> {children}
    </button>
  );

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
          <Item onClick={copyLink} icon={LinkIcon} tid="share-copy-link">Copy link</Item>
          <Item onClick={downloadPolaroid} icon={Download} tid="share-download-polaroid">Download Polaroid</Item>
          <div className="my-1 border-t border-border" />
          <Item onClick={() => openSocial("x")} icon={ExternalLink} tid="share-x">Share on X</Item>
          <Item onClick={() => openSocial("facebook")} icon={ExternalLink} tid="share-facebook">Share on Facebook</Item>
          <Item onClick={() => openSocial("whatsapp")} icon={ExternalLink} tid="share-whatsapp">Share on WhatsApp</Item>
        </div>
      )}
    </div>
  );
}

export default ShareSpriteButton;
