import { useState } from "react";
import { Link } from "react-router-dom";
import { Crown, X } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const KEY = "pg-pro-nudge-dismissed";
const SNOOZE_DAYS = 3;
const MIN_SCANS = 3;

// Subtle dismissible "Remove ads — Go Pro" pill shown to logged-in non-Pro
// users who have already scanned a few vehicles (so it feels earned, not pushy).
// Never shown to guests or Pro members. Comes back a few days after dismiss.
export default function ProNudge() {
  const { user } = useAuth();

  const [hidden, setHidden] = useState(() => {
    try {
      const ts = Number(localStorage.getItem(KEY) || 0);
      return ts > 0 && Date.now() - ts < SNOOZE_DAYS * 24 * 60 * 60 * 1000;
    } catch {
      return false;
    }
  });

  const eligible =
    !!user &&
    !user.is_guest &&
    !user.is_pro &&
    (user.scans_used || 0) >= MIN_SCANS;
  if (!eligible || hidden) return null;

  const dismiss = () => {
    setHidden(true);
    try {
      localStorage.setItem(KEY, String(Date.now()));
    } catch {
      /* ignore */
    }
  };

  return (
    <div
      data-testid="pro-nudge"
      className="mb-6 flex items-center gap-3 rounded-full border-2 border-primary/40 bg-primary/10 py-1.5 pl-4 pr-1.5"
    >
      <Crown className="h-4 w-4 shrink-0 text-primary" />
      <p className="flex-1 truncate font-nunito text-sm text-foreground">
        Enjoying PixelGarage ad-free?{" "}
        <Link
          to="/pro"
          data-testid="pro-nudge-link"
          className="font-fredoka font-semibold text-primary hover:underline"
        >
          Remove ads — Go Pro
        </Link>
      </p>
      <button
        data-testid="pro-nudge-dismiss"
        onClick={dismiss}
        aria-label="Dismiss"
        className="shrink-0 rounded-full p-1.5 text-muted-foreground transition-colors hover:bg-primary/15 hover:text-foreground"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}
