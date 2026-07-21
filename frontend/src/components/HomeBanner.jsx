import { useEffect, useRef, useState } from "react";
import { Sparkles } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useSettings } from "@/context/SettingsContext";
import HolidayEffects from "@/components/HolidayEffects";
import { resolveBanner, resolveGreeting } from "@/lib/homeBanner";
import { playSfx } from "@/lib/sfx";

const WARM_UP_TAPS = 5; // taps on the banner to "warm up the garage" (secret theme)

// Dynamic cozy pixel-art welcome hero: scene + greeting shift by local time of
// day and by the active recognized holiday, with holiday particles behind it.
export default function HomeBanner({ firstName }) {
  const { holiday, holidayApplies } = useTheme();
  const { settings, fireThemeEvent } = useSettings();
  const reduce = settings.reducedMotion;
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
      onClick={handleWarmUp}
      className={`relative mb-8 h-72 cursor-pointer select-none overflow-hidden rounded-3xl border-2 border-b-4 border-border shadow-[0_6px_0_0_hsl(var(--border))] sm:h-80 lg:h-96 ${
        revving ? "banner-rev" : ""
      }`}
    >
      {/* Holiday particles BEHIND the scene (depth) */}
      <HolidayEffects scoped place="back" />

      {/* Banner scene */}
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

      {/* Legibility scrims */}
      <div className="absolute inset-0 z-20 bg-gradient-to-t from-black/75 via-black/25 to-black/10" />
      <div className="absolute inset-0 z-20 bg-gradient-to-r from-black/45 to-transparent" />

      {/* Welcome greeting */}
      <div className="absolute inset-0 z-40 flex flex-col justify-end p-5 sm:p-8">
        <span className="mb-2 inline-flex w-fit items-center gap-2 rounded-full border-2 border-white/25 bg-black/30 px-3 py-1 font-vt323 text-xs uppercase tracking-widest text-white/90 backdrop-blur-sm">
          <Sparkles className="h-3.5 w-3.5" /> {greeting.badge}
        </span>
        <h1 className="font-fredoka text-3xl font-bold tracking-tight text-white drop-shadow-[0_2px_8px_rgba(0,0,0,0.7)] sm:text-5xl">
          {greeting.title}
        </h1>
        <p className="mt-1.5 max-w-lg font-nunito text-sm text-white/85 drop-shadow-[0_1px_5px_rgba(0,0,0,0.8)] sm:text-base">
          {greeting.subtitle}
        </p>
      </div>
    </div>
  );
}
