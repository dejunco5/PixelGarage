import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, TrendingUp, Flame } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useSettings } from "@/context/SettingsContext";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";
import HolidayEffects from "@/components/HolidayEffects";
import { resolveBanner, resolveGreeting } from "@/lib/homeBanner";
import { playSfx } from "@/lib/sfx";

const WARM_UP_TAPS = 5; // taps on the banner to "warm up the garage" (secret theme)

// Dynamic cozy pixel-art welcome hero: scene + greeting shift by local time of
// day and by the active recognized holiday, with holiday particles behind it.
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
  const { src, bucket } = resolveBanner({ holidayId });
  const greeting = resolveGreeting({
    holidayId,
    holidayLabel: holidayApplies ? holiday?.label : "",
    firstName,
  });
  const [loaded, setLoaded] = useState(false);
  const [revving, setRevving] = useState(false);
  const imgRef = useRef(null);
  const tapsRef = useRef(0);
  const firedRef = useRef(false);

  // Easter egg: tapping the banner a few times "warms up the garage" and unlocks
  // the secret Japanese Garage theme (server records it via a theme event).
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

  // Gentle scroll parallax — disabled when reduced motion is requested.
  useEffect(() => {
    if (reduce) return;
    let raf = 0;
    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const y = window.scrollY || 0;
        if (imgRef.current) {
          imgRef.current.style.transform = `translate3d(0, ${Math.min(y * 0.18, 64)}px, 0) scale(1.12)`;
        }
      });
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      cancelAnimationFrame(raf);
    };
  }, [reduce]);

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
      className={`relative mb-8 h-72 cursor-pointer select-none overflow-hidden rounded-3xl border-2 border-b-4 border-border shadow-[0_6px_0_0_hsl(var(--border))] sm:h-80 lg:h-96 ${
        revving ? "banner-rev" : ""
      }`}
    >
      {/* Holiday particles BEHIND the scene (depth) */}
      <HolidayEffects scoped place="back" />

      {/* Banner scene. onLoad here only triggers a fade-in once the image is
          ready; jsx-a11y/no-noninteractive-element-interactions is disabled
          for this file in eslint.config.js — its default handler set groups
          onLoad under "image events" alongside real interaction handlers,
          but it has no keyboard/click semantics to fix; this <img> isn't
          interactive and shouldn't be made focusable. */}
      <img
        ref={imgRef}
        src={src}
        alt="Cozy pixel-art street scene welcoming you home"
        onLoad={() => setLoaded(true)}
        className={`absolute inset-0 z-10 h-full w-full scale-110 object-cover object-[center_80%] transition-opacity duration-700 ${
          loaded ? "opacity-100" : "opacity-0"
        }`}
        style={reduce ? undefined : { willChange: "transform" }}
      />

      {/* Legibility scrims — weighted to the TOP so the bottom of the art stays clear */}
      <div className="absolute inset-0 z-20 bg-gradient-to-b from-black/75 via-black/25 to-black/10" />
      <div className="absolute inset-0 z-20 bg-gradient-to-r from-black/45 to-transparent" />

      {/* Progress strip: level + streak at a glance */}
      {progress && (
        <div data-testid="home-stats-strip" className="absolute right-4 top-4 z-40 flex items-center gap-2">
          <span
            data-testid="home-stat-level"
            title={progress.title}
            className="flex items-center gap-1.5 rounded-full border-2 border-white/25 bg-black/40 px-2.5 py-1 font-fredoka text-xs font-bold text-white backdrop-blur-sm"
          >
            <TrendingUp className="h-3.5 w-3.5" /> Lv {progress.level}
          </span>
          {progress.streak > 0 && (
            <span
              data-testid="home-stat-streak"
              className="flex items-center gap-1.5 rounded-full border-2 border-white/25 bg-black/40 px-2.5 py-1 font-fredoka text-xs font-bold text-white backdrop-blur-sm"
            >
              <Flame className="h-3.5 w-3.5 text-primary" /> {progress.streak}
            </span>
          )}
        </div>
      )}

      {/* Welcome greeting — top row, in line with the level/streak badges */}
      <div className="absolute inset-0 z-40 flex flex-col justify-start px-5 pt-4 sm:px-8">
        <span className="mb-2 inline-flex w-fit items-center gap-2 rounded-full border-2 border-white/25 bg-black/30 px-3 py-1 font-vt323 text-xs uppercase tracking-widest text-white/90 backdrop-blur-sm">
          <Sparkles className="h-3.5 w-3.5" /> {greeting.badge}
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-white drop-shadow-[0_2px_8px_rgba(0,0,0,0.7)] sm:text-5xl">
          {greeting.title}
        </h1>
        <p className="mt-1.5 max-w-lg font-nunito text-sm text-white/85 drop-shadow-[0_1px_5px_rgba(0,0,0,0.8)] sm:text-base">
          {isGuest
            ? "Turn any car, bike, plane or boat into collectible pixel art — then map your drives and build a garage worth showing off."
            : greeting.subtitle}
        </p>
        {isGuest && (
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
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
            <span className="font-nunito text-xs text-white/80 drop-shadow-[0_1px_5px_rgba(0,0,0,0.9)] sm:text-sm">
              Free forever · no card needed
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
