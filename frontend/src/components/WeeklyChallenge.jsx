import { useState, useEffect } from "react";
import {
  Trophy, Flame, Leaf, Bike, Palette, Truck, Route as RouteIcon,
  MapPinned, Mountain, Zap, Cog, Users, CheckCircle2, Loader2,
  CarFront, Crown, Star, Waves, Snowflake, Dumbbell, Ship, Plane,
  Caravan, Hourglass, Tag, Building2, Upload, TreePine, Radio,
} from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { Skeleton } from "@/components/Skeleton";

const ICONS = {
  Flame, Leaf, Bike, Palette, Truck, Route: RouteIcon, MapPinned, Mountain, Zap, Cog, Trophy,
  CarFront, Crown, Star, Waves, Snowflake, Dumbbell, Ship, Plane,
  Caravan, Hourglass, Tag, Building2, Upload, TreePine, Radio,
};

function timeLeft(iso) {
  const ms = new Date(iso).getTime() - Date.now();
  if (ms <= 0) return "ending soon";
  const days = Math.floor(ms / 86400000);
  const hours = Math.floor((ms % 86400000) / 3600000);
  if (days >= 1) return `${days}d ${hours}h left`;
  const mins = Math.floor((ms % 3600000) / 60000);
  return `${hours}h ${mins}m left`;
}

function Avatar({ c }) {
  return c.picture ? (
    <img
      src={mediaUrl(c.picture)}
      alt={c.name}
      title={`${c.name} · ${c.value}`}
      className="h-7 w-7 rounded-full border-2 border-card object-cover"
    />
  ) : (
    <span
      title={`${c.name} · ${c.value}`}
      className="flex h-7 w-7 items-center justify-center rounded-full border-2 border-card bg-primary/20 font-fredoka text-[11px] font-bold text-primary"
    >
      {(c.name || "?").charAt(0).toUpperCase()}
    </span>
  );
}

export default function WeeklyChallenge({ compact = false, className = "" }) {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    api
      .get("/community/challenge")
      .then(({ data: d }) => {
        if (!cancelled) setData(d);
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) {
    return (
      <div data-testid="weekly-challenge-loading" className="card-cozy p-5">
        <div className="flex items-center gap-3">
          <Skeleton className="h-10 w-10 shrink-0 rounded-2xl" />
          <div className="min-w-0 flex-1">
            <Skeleton className="mb-2 h-3 w-40" />
            <Skeleton className="h-5 w-56" />
          </div>
          <Skeleton className="h-6 w-20 rounded-full" />
        </div>
        <Skeleton className="mt-4 h-3 w-full" />
        <Skeleton className="mt-3 h-3 w-24" />
      </div>
    );
  }
  if (!data) return null;

  const Icon = ICONS[data.icon] || Trophy;
  const isReal = user && !user.is_guest;

  return (
    <section
      data-testid="weekly-challenge"
      className={`card-cozy p-5 ${compact ? "" : "sm:p-6"} ${className}`}
    >
      <div className="mb-3 flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border-2 border-b-4 border-primary/40 bg-primary/10 text-primary">
            <Icon className="h-6 w-6" />
          </span>
          <div>
            <span className="font-vt323 text-sm uppercase tracking-widest text-primary">
              Weekly community challenge
            </span>
            <h3 data-testid="challenge-title" className="font-fredoka text-xl font-bold leading-tight text-foreground">
              {data.title}
            </h3>
            <p className="mt-0.5 font-nunito text-sm text-muted-foreground">{data.description}</p>
          </div>
        </div>
        <span
          data-testid="challenge-timeleft"
          className="hidden shrink-0 rounded-full border-2 border-border bg-card px-2.5 py-1 font-vt323 text-xs uppercase tracking-wider text-muted-foreground sm:inline-block"
        >
          {timeLeft(data.ends_at)}
        </span>
      </div>

      {/* Progress */}
      <div className="mt-4">
        <div className="mb-1.5 flex items-end justify-between gap-2">
          <span className="font-fredoka text-sm font-bold text-foreground">
            <span data-testid="challenge-total">{data.total.toLocaleString()}</span>
            <span className="text-muted-foreground"> / {data.target.toLocaleString()} {data.unit}</span>
          </span>
          {data.completed ? (
            <span
              data-testid="challenge-complete"
              className="flex items-center gap-1 font-fredoka text-sm font-bold text-emerald-600 dark:text-emerald-400"
            >
              <CheckCircle2 className="h-4 w-4" /> Goal smashed!
            </span>
          ) : (
            <span className="font-fredoka text-sm font-bold text-primary">{data.percent}%</span>
          )}
        </div>
        <div className="h-3 w-full overflow-hidden rounded-full border-2 border-border bg-muted">
          <div
            data-testid="challenge-progress-bar"
            className={`h-full rounded-full transition-[width] duration-700 ${
              data.completed ? "bg-emerald-500" : "bg-primary"
            }`}
            style={{ width: `${Math.max(data.percent, 3)}%` }}
          />
        </div>
      </div>

      {/* Footer: your contribution + contributors */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        {isReal ? (
          <span
            data-testid="challenge-me"
            className="rounded-full border-2 border-primary/40 bg-primary/10 px-3 py-1 font-fredoka text-xs font-semibold text-primary"
          >
            You've added {data.me.toLocaleString()} {data.me === 1 ? data.unit.replace(/s$/, "") : data.unit}
          </span>
        ) : (
          <span className="font-nunito text-xs text-muted-foreground">
            Sign up to join the challenge and climb the board.
          </span>
        )}
        {data.contributors.length > 0 && (
          <div className="flex items-center gap-2" data-testid="challenge-contributors">
            <Users className="h-3.5 w-3.5 text-muted-foreground" />
            <div className="flex -space-x-2">
              {data.contributors.map((c) => (
                <Avatar key={c.user_id} c={c} />
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
