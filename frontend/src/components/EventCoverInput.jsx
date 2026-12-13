import { useRef, useState } from "react";
import { toast } from "sonner";
import { ImagePlus, X, Loader2 } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { downscaleImage } from "@/lib/image";

// Optional event cover photo: pick, preview, replace or remove.
export default function EventCoverInput({ value, onChange, onBusy }) {
  const input = useRef(null);
  const pickId = useRef(0); // only the latest pick (or a removal) may set the cover
  const [busy, setBusy] = useState(false);
  const setWorking = (v) => { setBusy(v); onBusy?.(v); };
  const remove = () => { pickId.current += 1; setWorking(false); onChange(null); };
  const pick = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const id = ++pickId.current;
    setWorking(true);
    try {
      let blob = file;
      if (/image\/hei(c|f)/i.test(file.type || "") || /\.(heic|heif)$/i.test(file.name || "")) {
        const { default: heic2any } = await import("heic2any"); // iPhone photos
        const out = await heic2any({ blob: file, toType: "image/jpeg", quality: 0.9 });
        blob = Array.isArray(out) ? out[0] : out;
      }
      const url = await downscaleImage(blob, 1600);
      if (id === pickId.current) onChange(url);
    } catch {
      if (id === pickId.current) toast.error("Couldn't read that image. Please try another photo.");
    } finally {
      if (id === pickId.current) setWorking(false);
    }
  };
  const src = value ? (value.startsWith("data:") ? value : mediaUrl(value)) : null;
  return (
    <div className="flex flex-col gap-2" data-testid="event-cover-input">
      <input ref={input} type="file" accept="image/*" className="hidden" onChange={pick} data-testid="event-cover-file" />
      {src ? (
        <div className="relative overflow-hidden rounded-xl border-2 border-border">
          <img src={src} alt="Event cover" data-testid="event-cover-preview" className="aspect-[16/9] w-full object-cover" />
          <div className="absolute right-2 top-2 flex gap-2">
            <button type="button" data-testid="event-cover-replace" onClick={() => input.current?.click()} className="btn-ghost-cozy px-3 py-1.5 text-xs">Replace</button>
            <button type="button" data-testid="event-cover-remove" onClick={remove} title="Remove cover" aria-label="Remove cover" className="btn-ghost-cozy px-2 py-1.5 text-xs"><X className="h-3.5 w-3.5" /></button>
          </div>
        </div>
      ) : (
        <button type="button" data-testid="event-cover-add" onClick={() => input.current?.click()}
          className="flex aspect-[16/9] w-full flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-border bg-muted/40 font-fredoka text-sm font-semibold text-muted-foreground transition-colors hover:border-primary hover:text-primary">
          {busy ? <Loader2 className="h-6 w-6 animate-spin" /> : <ImagePlus className="h-6 w-6" />} {busy ? "Preparing photo…" : "Add a cover photo"}
        </button>
      )}
    </div>
  );
}
