import { useState } from "react";
import { Link } from "react-router-dom";
import { PartyPopper, X } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { markScrollTop } from "@/lib/scrollIntent";

const YEAR = new Date().getFullYear();

// Slim announcement shown while a holiday theme is auto-applied. Dismissed
// per holiday+year so it appears once per season.
export default function HolidayBanner() {
  const { holiday, holidayApplies } = useTheme();
  const key = holiday ? `pg-holiday-banner-${holiday.id}-${YEAR}` : null;
  const [closed, setClosed] = useState(() => (key ? localStorage.getItem(key) === "1" : true));

  if (!holidayApplies || closed) return null;

  const dismiss = () => {
    setClosed(true);
    try { localStorage.setItem(key, "1"); } catch { /* ignore */ }
  };

  return (
    <div
      data-testid="holiday-banner"
      className="mb-6 flex items-center gap-3 rounded-2xl border-2 border-b-4 border-border bg-card p-3 sm:p-4"
    >
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary/15 text-primary">
        <PartyPopper className="h-5 w-5" />
      </span>
      <p className="flex-1 font-nunito text-sm text-foreground">
        <b className="font-fredoka">Happy {holiday.label}!</b> We've dressed up the app with a festive
        theme. You can switch it off any time in{" "}
        <Link
          to="/settings"
          onClick={markScrollTop}
          data-testid="holiday-banner-settings"
          className="font-semibold text-primary hover:underline"
        >
          Settings → Appearance
        </Link>
        .
      </p>
      <button
        data-testid="holiday-banner-dismiss"
        onClick={dismiss}
        aria-label="Dismiss"
        className="shrink-0 rounded-lg p-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
      >
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}
