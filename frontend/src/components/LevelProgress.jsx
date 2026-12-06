import { TrendingUp } from "lucide-react";

// Driver level card: level ring + title + XP bar toward the next level.
export default function LevelProgress({ level }) {
  if (!level) return null;
  const pct = Math.min(100, Math.max(0, level.percent || 0));
  const r = 34;
  const c = 2 * Math.PI * r;
  const dash = (pct / 100) * c;

  return (
    <div
      data-testid="level-progress"
      className="card-cozy flex items-center gap-5 p-5"
    >
      {/* Ring */}
      <div className="relative h-24 w-24 shrink-0">
        <svg className="h-24 w-24 -rotate-90" viewBox="0 0 80 80">
          <circle cx="40" cy="40" r={r} fill="none" stroke="hsl(var(--muted))" strokeWidth="7" />
          <circle
            cx="40" cy="40" r={r} fill="none" stroke="hsl(var(--primary))" strokeWidth="7"
            strokeLinecap="round" strokeDasharray={`${dash} ${c}`}
            className="transition-[stroke-dasharray] duration-700"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground">Lvl</span>
          <span data-testid="level-number" className="font-fredoka text-2xl font-bold leading-none text-foreground">
            {level.level}
          </span>
        </div>
      </div>

      {/* Title + bar */}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <TrendingUp className="h-4 w-4 text-primary" />
          <span data-testid="level-title" className="font-fredoka text-lg font-bold text-foreground">
            {level.title}
          </span>
        </div>
        <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full border-2 border-border bg-muted">
          <div
            data-testid="level-xp-bar"
            className="h-full rounded-full bg-primary transition-[width] duration-700"
            style={{ width: `${Math.max(pct, 3)}%` }}
          />
        </div>
        <div className="mt-1.5 flex items-center justify-between font-nunito text-xs text-muted-foreground">
          <span data-testid="level-xp">{level.xp.toLocaleString()} XP</span>
          <span>
            {level.xp_to_next.toLocaleString()} XP to Level {level.level + 1}
            {level.next_title && level.next_title.level === level.level + 1
              ? ` · ${level.next_title.title}`
              : ""}
          </span>
        </div>
      </div>
    </div>
  );
}
