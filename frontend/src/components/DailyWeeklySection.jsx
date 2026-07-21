import { Target } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { SectionHeading, RevealSection } from "@/components/SectionHeading";
import DailyQuests from "@/components/DailyQuests";
import WeeklyChallenge from "@/components/WeeklyChallenge";

// Groups the recurring engagement widgets: today's quests + the weekly
// community challenge. Logged-in only (guests have nothing to track here).
export default function DailyWeeklySection() {
  const { user } = useAuth();
  if (!user || user.is_guest) return null;

  return (
    <RevealSection testid="home-dailies-section" delay={0.08}>
      <SectionHeading
        eyebrow="Your Dailies"
        title="Daily & Weekly"
        Icon={Target}
        accent="primary"
        testid="dailies-heading"
      />
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <DailyQuests className="h-full" />
        <WeeklyChallenge className="h-full" />
      </div>
    </RevealSection>
  );
}
