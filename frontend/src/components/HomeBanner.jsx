import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, TrendingUp, Flame } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useSettings } from "@/context/SettingsContext";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";
import HolidayEffects from "@/components/HolidayEffects";
import { resolveGreeting, timeBucket } from "@/lib/homeBanner";
import { playSfx } from "@/lib/sfx";

const WARM_UP_TAPS = 5; // taps on the hero to "warm up the garage" (secret theme)

// Info-only welcome hero: greeting + progress shift by local time of day and by
// the active recognized holiday, with holiday particles drifting behind it.
export default function HomeBanner({ firstName }) {
  const { holiday, holidayApplies } = useTheme();
  const { settings, fireThemeEvent } = useSettings();
  const { user } = useAuth();
  const navigate = useNavigate();
  const isGuest = user?.is_guest;
  const reduce = settings.reducedMotion;
  const [progress, setProgress] = useState(null);

  useEffect(() => {
    if (!user || user.is_guest) {
      setProgress(null);
      return;
    }
    api
      .get("/profile")
      .then(({ data }) => setProgress({ level: data.level?.level, title: data.level?.title, streak: data.stats?.quest_streak || 0 }))
      .catch(() => setProgress(null));
  }, [user]);

  const holidayId = holidayApplies ? holiday?.id : null;
  const bucket = timeBucket();
  const greeting = resolveGreeting({
    holidayId,
    holidayLabel: holidayApplies ? holiday?.label : "",
    firstName,
  });
  const [revving, setRevving] = useState(false);
  const tapsRef = useRef(0);
  const firedRef = useRef(false);

  // Easter egg: tapping the hero a few times "warms up the garage" and unlocks
  // the secret Cozy Garage theme (server records it via a theme event).
  const handleWarmUp = () => {
    playSfx("rev");
    if (!reduce) {
      setRevving(true);
      setTimeout(() => setRevving(false), 220);
    }
    if (firedRef.current) return;
    tapsRef.current += 1;
    if (tapsRef.current >= WARM_UP_TAPS) {
      firedRef.current = true;
      fireThemeEvent?.("warm_garage");
    }
  };

  return (
    <div
      data-testid="home-banner"
      data-bucket={bucket}
      role="button"
      tabIndex={0}
      onClick={handleWarmUp}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          handleWarmUp();
        }
      }}
      className={`relative mb-8 cursor-pointer select-none overflow-hidden rounded-3xl border-2 border-b-4 border-border bg-card p-5 shadow-[0_6px_0_0_hsl(var(--border))] sm:p-8 ${
        revving ? "banner-rev" : ""
      }`}
    >
      {/* Holiday particles drifting behind the content */}
      <HolidayEffects scoped place="back" />

      {/* Progress strip: level + streak at a glance */}
      {progress && (
        <div data-testid="home-stats-strip" className="absolute right-4 top-4 z-40 flex items-center gap-2">
          <span
            data-testid="home-stat-level"
            title={progress.title}
            className="flex items-center gap-1.5 rounded-full border-2 border-border bg-card/80 px-2.5 py-1 font-fredoka text-xs font-bold text-foreground backdrop-blur-sm"
          >
            <TrendingUp className="h-3.5 w-3.5 text-primary" /> Lv {progress.level}
          </span>
          {progress.streak > 0 && (
            <span
              data-testid="home-stat-streak"
              className="flex items-center gap-1.5 rounded-full border-2 border-border bg-card/80 px-2.5 py-1 font-fredoka text-xs font-bold text-foreground backdrop-blur-sm"
            >
              <Flame className="h-3.5 w-3.5 text-primary" /> {progress.streak}
            </span>
          )}
        </div>
      )}

      {/* Welcome greeting */}
      <div className="relative z-30 flex flex-col">
        <span className="mb-3 inline-flex w-fit items-center gap-2 rounded-full border-2 border-border bg-secondary/15 px-3 py-1 font-vt323 text-xs uppercase tracking-widest text-secondary">
          <Sparkles className="h-3.5 w-3.5" /> {greeting.badge}
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-5xl">
          {greeting.title}
        </h1>
        <p className="mt-2 max-w-lg font-nunito text-sm text-muted-foreground sm:text-base">
          {isGuest
            ? "Turn any car, bike, plane or boat into collectible artwork — then map your drives and build a garage worth showing off."
            : greeting.subtitle}
        </p>
        {isGuest && (
          <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-2">
            <button
              data-testid="home-guest-signup"
              onClick={(e) => {
                e.stopPropagation();
                navigate("/login?mode=register");
              }}
              className="btn-primary-cozy px-5 py-2.5 text-sm"
            >
              Create your free garage
            </button>
            <span className="font-nunito text-xs text-muted-foreground sm:text-sm">
              Free forever · no card needed
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
