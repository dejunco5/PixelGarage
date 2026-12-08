import { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import { Star, Sparkles, ArrowRight } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";
import { SkeletonSpotlight } from "@/components/Skeleton";
import HolidayEffects from "@/components/HolidayEffects";

// Rotating weekly category spotlight ("Vehicle of the Week"). Tapping it heads
// to Scan (the goal is to scan a matching ride); a match earns the Spotlight
// Spotter badge + bonus XP. Icon-left layout works full-width or in a grid cell.
export default function SpotlightCard({ className = "" }) {
  const { user } = useAuth();
  const [spot, setSpot] = useState(undefined);

  const load = useCallback(() => {
    api
      .get("/spotlight/active")
      .then(({ data }) => setSpot(data.active || null))
      .catch(() => setSpot(null));
  }, []);

  useEffect(() => {
    load();
    window.addEventListener(QUESTS_REFRESH_EVENT, load);
    return () => window.removeEventListener(QUESTS_REFRESH_EVENT, load);
  }, [load]);

  if (spot === undefined) return <SkeletonSpotlight className={className} />;
  if (!spot) return null;

  const isGuest = !user || user.is_guest;
  const spotted = !isGuest && spot.progress > 0;
  const to = isGuest ? "/login?mode=register" : "/capture";
  const cta = isGuest ? "Sign up to play along" : spotted ? "Spot another" : "Scan a matching ride";

  return (
    <Link
      to={to}
      data-testid="vehicle-spotlight"
      className={`group relative flex h-full flex-col overflow-hidden rounded-2xl border-2 border-b-4 border-secondary/50 bg-secondary/5 p-5 transition-transform duration-150 hover:-translate-y-0.5 ${className}`}
    >
      {/* Holiday particles drifting behind the content (matches the Home hero) */}
      <HolidayEffects scoped place="spotlight" />

      <div className="relative z-10 flex items-start gap-4">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border-2 border-b-4 border-secondary/40 bg-secondary/15 text-secondary transition-colors group-hover:bg-secondary group-hover:text-secondary-foreground">
          <Star className="h-5 w-5" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <span className="block font-vt323 text-[11px] uppercase tracking-widest text-secondary">
                This week's spotlight
              </span>
              <h3 data-testid="spotlight-label" className="font-fredoka text-lg font-bold leading-tight text-foreground">
                {spot.label}
              </h3>
            </div>
            {spotted && (
              <span
                data-testid="spotlight-progress"
                className="flex shrink-0 items-center gap-1 rounded-full border-2 border-secondary/40 bg-secondary/10 px-2.5 py-1 font-fredoka text-xs font-bold text-secondary"
              >
                <Sparkles className="h-3.5 w-3.5" /> {spot.progress} spotted
              </span>
            )}
          </div>
          <p className="mt-2 font-nunito text-sm text-muted-foreground">{spot.blurb}</p>
          <span className="mt-3 flex items-center gap-1.5 font-fredoka text-sm font-semibold text-secondary">
            {cta}
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </span>
        </div>
      </div>
    </Link>
  );
}
