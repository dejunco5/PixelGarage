import {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap,
  BatteryCharging, Lock,
} from "lucide-react";

const ICONS = {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging,
};

const TIER_COLOR = {
  bronze: "#cd7f32",
  silver: "#c0c0c0",
  gold: "#ffd700",
  platinum: "#00ffff",
};

export default function BadgeCard({ badge }) {
  const Icon = ICONS[badge.icon] || Sparkles;
  const earned = badge.earned;
  const color = TIER_COLOR[badge.tier] || "#00ffff";

  return (
    <div
      data-testid={`badge-${badge.id}`}
      className="relative flex flex-col items-center gap-2 border p-4 text-center transition-transform duration-150 hover:-translate-y-1"
      style={{
        borderColor: earned ? `${color}66` : "#1e2230",
        background: earned ? "#0b0c10" : "#080809",
        boxShadow: earned ? `0 0 18px ${color}22` : "none",
      }}
    >
      <div
        className="flex h-14 w-14 items-center justify-center border"
        style={{
          borderColor: earned ? color : "#2a2f3a",
          color: earned ? color : "#3a4150",
          filter: earned ? "none" : "grayscale(1)",
        }}
      >
        {earned ? <Icon className="h-7 w-7" /> : <Lock className="h-6 w-6" />}
      </div>
      <p
        className="font-display text-sm font-bold tracking-tight"
        style={{ color: earned ? "#fff" : "#4A5568" }}
      >
        {badge.name}
      </p>
      <p className="font-mono text-[10px] leading-snug text-[#4A5568]">
        {badge.description}
      </p>
      {earned && (
        <span
          className="mt-1 font-mono text-[9px] uppercase tracking-[0.2em]"
          style={{ color }}
        >
          {badge.tier} · unlocked
        </span>
      )}
    </div>
  );
}
