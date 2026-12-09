import { Link } from "react-router-dom";
import { ScanLine, Route as RouteIcon, CalendarPlus, ArrowRight } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import StreakRiskBanner from "@/components/StreakRiskBanner";
import HomeBanner from "@/components/HomeBanner";
import SeasonalSection from "@/components/SeasonalSection";
import DailyWeeklySection from "@/components/DailyWeeklySection";
import SpotlightCard from "@/components/SpotlightCard";

function ChoiceCard({ to, testid, Icon, tag, title, prompt, cta }) {
  return (
    <Link
      to={to}
      data-testid={testid}
      className="card-cozy group relative flex flex-col gap-4 overflow-hidden p-7 transition-transform duration-150 hover:-translate-y-1"
    >
      <div className="flex items-center gap-4">
        <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border-2 border-b-4 border-primary/40 bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
          <Icon className="h-7 w-7" />
        </span>
        <div className="min-w-0 space-y-0.5">
          <span className="block font-vt323 text-[13px] uppercase tracking-widest text-primary">{tag}</span>
          <h2 className="font-fredoka text-2xl font-bold leading-tight text-foreground">{title}</h2>
        </div>
      </div>
      <p className="font-nunito text-base text-muted-foreground">{prompt}</p>
      <span className="mt-auto flex items-center gap-2 font-fredoka text-sm font-semibold text-primary">
        {cta}
        <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
      </span>
    </Link>
  );
}

export default function HomePage() {
  const { user } = useAuth();
  const firstName = (user?.name || "").split(" ")[0] || "driver";

  return (
    <div data-testid="home-page" className="mx-auto max-w-4xl">
      <StreakRiskBanner />
      <HomeBanner firstName={firstName} />

      {/* Grouped engagement: seasonal (what's live now) then recurring dailies. */}
      <div className="mt-2 flex flex-col gap-10">
        <SeasonalSection />
        {user && !user.is_guest ? <DailyWeeklySection /> : <SpotlightCard />}
      </div>

      {/* Primary actions */}
      <div className="mt-10 grid grid-cols-1 gap-6 border-t-2 border-dashed border-border/50 pt-10 sm:grid-cols-2 lg:grid-cols-3">
        <ChoiceCard
          to="/capture"
          testid="home-scan-card"
          Icon={ScanLine}
          tag="Spot it"
          title="Scan a ride"
          prompt="Point, shoot, and watch our AI turn any car, plane, or machine into a crisp piece of artwork for your collection."
          cta="Start scanning"
        />
        <ChoiceCard
          to="/garage?tab=routes&new=1"
          testid="home-routes-card"
          Icon={RouteIcon}
          tag="Log it"
          title="Track a route"
          prompt="Record your drive live, plot it on the map, or import a GPX — then relive every mile with weather and stats baked in."
          cta="Start a route"
        />
        <ChoiceCard
          to="/feed?view=events&host=1"
          testid="home-host-event-card"
          Icon={CalendarPlus}
          tag="Gather up"
          title="Host an event"
          prompt="Rally the community for a meetup, cruise, or show — set the place and time, and drivers nearby can join in."
          cta="Start planning"
        />
      </div>
    </div>
  );
}
