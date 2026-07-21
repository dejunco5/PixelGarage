import { useState, useEffect, useCallback } from "react";
import { Star, Sparkles } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";

// Rotating weekly category spotlight ("Vehicle of the Week"). Scanning a matching
// vehicle this week earns the Spotlight Spotter badge + bonus XP. Icon-left
// layout works equally well full-width or in a half-width grid cell.
export default function SpotlightCard({ className = "" }) {
  const { user } = useAuth();
  const [spot, setSpot] = useState(null);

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

  if (!spot) return null;

  const spotted = user && !user.is_guest && spot.progress > 0;

  return (
    <section
      data-testid="vehicle-spotlight"
      className={`flex h-full flex-col rounded-2xl border-2 border-b-4 border-secondary/50 bg-secondary/5 p-5 ${className}`}
    >
      <div className="flex items-start gap-4">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border-2 border-b-4 border-secondary/40 bg-secondary/15 text-secondary">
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
        </div>
      </div>
    </section>
  );
}
