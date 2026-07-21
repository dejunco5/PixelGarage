import { useState, useEffect, useCallback } from "react";
import { Sparkles } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { QUESTS_REFRESH_EVENT } from "@/lib/quests";
import { SectionHeading, RevealSection } from "@/components/SectionHeading";
import HolidayHunt from "@/components/HolidayHunt";
import SpotlightCard from "@/components/SpotlightCard";

// Groups the always-on Vehicle-of-the-Week spotlight with the conditional
// Holiday Hunt. When a hunt is active it's a 2-up grid; otherwise the spotlight
// spans full width (the section is never empty — spotlight is always present).
export default function SeasonalSection() {
  const { user } = useAuth();
  const [hunt, setHunt] = useState(null);

  const load = useCallback(() => {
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

  const hasHunt = !!hunt;

  return (
    <RevealSection testid="home-seasonal-section">
      <SectionHeading
        eyebrow="Seasonal Events"
        title="What's in Season"
        Icon={Sparkles}
        accent="primary"
        testid="seasonal-heading"
      />
      <div className={`grid grid-cols-1 gap-6 ${hasHunt ? "md:grid-cols-2" : ""}`}>
        {hasHunt && <HolidayHunt hunt={hunt} />}
        <SpotlightCard />
      </div>
    </RevealSection>
  );
}
