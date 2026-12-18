import { Target } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { SectionHeading, RevealSection } from "@/components/SectionHeading";
import DailyQuests from "@/components/DailyQuests";
import WeeklyChallenge from "@/components/WeeklyChallenge";

// Today's quests and the weekly community challenge; guests see the challenge read-only with a sign-up prompt.
export default function DailyWeeklySection() {
  const { user } = useAuth();
  const guest = !user || user.is_guest;

  return (
    <RevealSection testid="home-dailies-section" delay={0.08}>
      <SectionHeading
        kicker="dailies"
        title="Daily & Weekly"
        Icon={Target}
        testid="dailies-heading"
      />
      {guest ? (
        <WeeklyChallenge />
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <DailyQuests className="h-full" />
          <WeeklyChallenge className="h-full" />
        </div>
      )}
    </RevealSection>
  );
}
