import { useState } from "react";
import { Link } from "react-router-dom";
import { ImageOff, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

// Shown when sprites are off because the user's Gemini key has no billing.
export default function SpriteBillingNotice({ compact = false, onRechecked, testid = "sprite-billing-notice" }) {
  const { setUser } = useAuth();
  const [busy, setBusy] = useState(false);

  const recheck = async () => {
    setBusy(true);
    try {
      await api.post("/profile/gemini-key/sprites-recheck");
      setUser((u) => (u ? { ...u, sprites_need_billing: false } : u));
      toast.success("Got it! Your next capture will try drawing artwork again.");
      onRechecked?.();
    } catch {
      toast.error("Couldn't update that just now. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      data-testid={testid}
      className={`flex items-start gap-3 rounded-2xl border-2 border-border bg-muted text-left ${compact ? "mb-6 px-4 py-3" : "mt-4 p-4"}`}
    >
      <ImageOff className="mt-0.5 icon-lg shrink-0 text-muted-foreground" />
      <div className="flex-1">
        <p className="font-nunito text-body text-foreground">
          <span className="font-bold">{compact ? "Artwork is off." : "Photo saved, no artwork this time."}</span>{" "}
          Scanning and identifying work on a free Gemini key, but Google only draws artworks once billing is
          turned on for your key's project. {compact && "Until then, your scans keep the photo."}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2">
          <Link
            data-testid={`${testid}-guide-link`}
            to="/guide/gemini-key"
            className="font-fredoka text-body font-semibold text-primary underline-offset-2 hover:underline"
          >
            How to turn on billing
          </Link>
          <button
            data-testid={`${testid}-recheck-btn`}
            onClick={recheck}
            disabled={busy}
            className="flex items-center gap-1.5 font-fredoka text-body font-semibold text-muted-foreground underline-offset-2 hover:underline disabled:opacity-50"
          >
            {busy && <Loader2 className="icon-sm animate-spin" />}
            I've turned on billing
          </button>
        </div>
      </div>
    </div>
  );
}
