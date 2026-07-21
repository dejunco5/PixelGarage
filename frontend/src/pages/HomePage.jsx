import { Link } from "react-router-dom";
import { ScanLine, Route as RouteIcon, CalendarPlus, ArrowRight, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import DailyQuests from "@/components/DailyQuests";
import StreakRiskBanner from "@/components/StreakRiskBanner";
import WeeklyChallenge from "@/components/WeeklyChallenge";

function ChoiceCard({ to, testid, Icon, tag, title, prompt, cta }) {
  return (
    <Link
      to={to}
      data-testid={testid}
      className="card-cozy group relative flex flex-col gap-4 overflow-hidden p-7 transition-transform duration-150 hover:-translate-y-1"
    >
      <span className="flex h-14 w-14 items-center justify-center rounded-2xl border-2 border-b-4 border-primary/40 bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
        <Icon className="h-7 w-7" />
      </span>
      <div className="space-y-1">
        <span className="font-vt323 text-sm uppercase tracking-widest text-primary">{tag}</span>
        <h2 className="font-fredoka text-2xl font-bold leading-tight text-foreground">{title}</h2>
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
      <div className="mb-10 text-center">
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border-2 border-border bg-card px-4 py-1.5 font-vt323 text-sm uppercase tracking-widest text-muted-foreground">
          <Sparkles className="h-4 w-4 text-primary" /> Welcome back
        </span>
        <h1 className="font-fredoka text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
          Rev up, <span className="text-primary">{firstName}</span>!
        </h1>
        <p className="mx-auto mt-3 max-w-lg font-nunito text-base text-muted-foreground">
          Your pixel garage is warmed up and ready. What's the plan today — spot a fresh ride or
          hit the open road?
        </p>
      </div>

      <div className="mb-6">
        <DailyQuests />
      </div>

      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        <ChoiceCard
          to="/scan"
          testid="home-scan-card"
          Icon={ScanLine}
          tag="Snap it"
          title="Scan a ride"
          prompt="Point, shoot, and watch our AI turn any car, plane, or machine into a crisp pixel-art sprite for your collection."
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

      <div className="mt-6">
        <WeeklyChallenge />
      </div>
    </div>
  );
}
