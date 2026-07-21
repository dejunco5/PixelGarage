import { useMemo } from "react";
import { useTheme } from "@/context/ThemeContext";
import { HOLIDAY_EFFECT } from "@/lib/themes";

// Per-effect particle styling. `rise` particles float up (embers, lanterns),
// the rest fall. Colors are drawn from the matching theme palette.
const FX = {
  snow:     { colors: ["#ffffff", "#e8f4ff"], size: [4, 9], rise: false, radius: "50%", count: 40, opacity: 0.9 },
  confetti: { colors: ["#f5c518", "#e0466a", "#3ea76a", "#5b8def", "#c65bd6"], size: [6, 11], rise: false, radius: "2px", count: 46, opacity: 0.9, spin: true },
  petals:   { colors: ["#ffb7d5", "#ff9ec4", "#ffd1e3"], size: [7, 13], rise: false, radius: "50% 0 50% 50%", count: 34, opacity: 0.85, spin: true },
  embers:   { colors: ["#ff9d3c", "#ffcf5c", "#ff6a2b"], size: [3, 7], rise: true, radius: "50%", count: 40, opacity: 0.85 },
  stars:    { colors: ["#ffe27a", "#fff4c2", "#e9d27a"], size: [4, 9], rise: false, radius: "50%", count: 34, opacity: 0.9, twinkle: true },
  clovers:  { colors: ["#2e9e5b", "#3fbf72", "#1f7d45"], size: [7, 12], rise: false, radius: "50% 50% 50% 0", count: 30, opacity: 0.8, spin: true },
  lanterns: { colors: ["#ffb24d", "#ff8a3d", "#ffd27a"], size: [10, 18], rise: true, radius: "45%", count: 20, opacity: 0.7 },
  bats:     { colors: ["#1a1420", "#241a2e", "#0f0b14"], size: [8, 15], rise: false, radius: "50% 50% 0 0", count: 26, opacity: 0.7, spin: true },
};

const rnd = (a, b) => a + Math.random() * (b - a);

export default function HolidayEffects({ scoped = false, place = "" }) {
  const { appliedTheme } = useTheme();
  const effect = HOLIDAY_EFFECT[appliedTheme];

  const particles = useMemo(() => {
    const cfg = FX[effect];
    if (!cfg) return null;
    return Array.from({ length: cfg.count }).map((_, i) => {
      const size = rnd(cfg.size[0], cfg.size[1]);
      const dur = rnd(cfg.rise ? 7 : 6, cfg.rise ? 15 : 13);
      return {
        key: i,
        left: `${rnd(0, 100)}%`,
        size,
        color: cfg.colors[i % cfg.colors.length],
        radius: cfg.radius,
        opacity: cfg.opacity,
        animationName: cfg.rise ? "hol-rise" : "hol-fall",
        animationDuration: `${dur}s`,
        animationDelay: `${-rnd(0, dur)}s`,
        drift: `${rnd(-60, 60)}px`,
        spin: cfg.spin ? `${rnd(180, 720)}deg` : "0deg",
        twinkle: !!cfg.twinkle,
      };
    });
  }, [effect]);

  if (!particles) return null;

  return (
    <div
      className={`holiday-fx${scoped ? " holiday-fx-scoped" : ""}`}
      data-testid={`holiday-fx${place ? `-${place}` : ""}-${effect}`}
      aria-hidden="true"
    >
      {particles.map((p) => (
        <span
          key={p.key}
          className={`holiday-particle${p.twinkle ? " hol-twinkle" : ""}`}
          style={{
            left: p.left,
            width: `${p.size}px`,
            height: `${p.size}px`,
            background: p.color,
            borderRadius: p.radius,
            opacity: p.opacity,
            animationName: p.animationName,
            animationDuration: p.animationDuration,
            animationDelay: p.animationDelay,
            "--drift": p.drift,
            "--spin": p.spin,
          }}
        />
      ))}
    </div>
  );
}
