import { useState } from "react";
import { X } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import AdSlot from "@/components/AdSlot";

const CLIENT = process.env.REACT_APP_ADSENSE_CLIENT;
const DISMISS_KEY = "pg-sticky-ad-dismissed";

// A dismissible anchor/sticky ad pinned to the bottom of the viewport. Sits
// above the mobile bottom nav bar (bottom-20) and at the bottom on desktop.
// Hidden for Pro users, when no AdSense client id is set, or once dismissed
// for the session.
export default function StickyAd() {
  const { user } = useAuth();
  const [dismissed, setDismissed] = useState(() => {
    try {
      return sessionStorage.getItem(DISMISS_KEY) === "1";
    } catch {
      return false;
    }
  });

  if (!CLIENT || (user && user.is_pro) || dismissed) return null;

  const dismiss = () => {
    try {
      sessionStorage.setItem(DISMISS_KEY, "1");
    } catch {
      /* ignore */
    }
    setDismissed(true);
  };

  return (
    <div
      data-testid="sticky-ad"
      className="fixed inset-x-0 bottom-[calc(6rem+env(safe-area-inset-bottom))] z-40 mx-auto w-full max-w-2xl px-3 md:bottom-3"
    >
      <div className="relative">
        <button
          data-testid="sticky-ad-close"
          onClick={dismiss}
          aria-label="Close ad"
          className="absolute -top-2 right-1 z-10 flex h-6 w-6 items-center justify-center rounded-full border-2 border-border bg-card text-muted-foreground shadow-md transition-colors hover:bg-destructive hover:text-destructive-foreground"
        >
          <X className="h-3.5 w-3.5" />
        </button>
        <AdSlot slot="" testid="sticky-ad-slot" slim label={false} nudge className="shadow-2xl" />
      </div>
    </div>
  );
}
