import { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import { Sparkles, Trophy, ArrowRight } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";
import { SectionHeading, RevealSection } from "@/components/SectionHeading";
import HolidayHunt from "@/components/HolidayHunt";

// Shown ONLY when something seasonal is live: an active Holiday Hunt and/or a
// running seasonal leaderboard. Otherwise it renders nothing.
export default function SeasonalSection() {
  const { user } = useAuth();
  const [hunt, setHunt] = useState(null);
  const [seasonalBoard, setSeasonalBoard] = useState(null);

  const load = useCallback(() => {
    api
      .get("/community/seasonal-leaderboard")
      .then(({ data }) => setSeasonalBoard(data.active || null))
      .catch(() => setSeasonalBoard(null));
    if (!user || user.is_guest) {
      setHunt(null);
      return;
    }
    api
      .get("/hunts/active")
      .then(({ data }) => setHunt(data.active || null))
      .catch(() => setHunt(null));
  }, [user]);

  useEffect(() => {
    load();
    window.addEventListener(QUESTS_REFRESH_EVENT, load);
    return () => window.removeEventListener(QUESTS_REFRESH_EVENT, load);
  }, [load]);

  // Nothing seasonal happening → hide the whole section.
  if (!hunt && !seasonalBoard) return null;

  return (
    <RevealSection testid="home-seasonal-section">
      <SectionHeading
        eyebrow="Seasonal Events"
        title="What's in Season"
        Icon={Sparkles}
        accent="primary"
        testid="seasonal-heading"
      />
      {hunt && <HolidayHunt hunt={hunt} />}
      {seasonalBoard && (
        <Link
          to={`/feed?view=discover&panel=seasonal&t=${Date.now()}`}
          data-testid="seasonal-leaderboard-link"
          className="group flex items-center justify-center gap-2 rounded-xl border-2 border-primary/40 bg-primary/5 px-4 py-2.5 font-fredoka text-sm font-semibold text-primary transition-colors hover:bg-primary/10"
        >
          <Trophy className="h-4 w-4" />
          See the {seasonalBoard.label} leaderboard
          <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
        </Link>
      )}
    </RevealSection>
  );
}
