import { useState, useEffect } from "react";
import {
  Trophy, Flame, Leaf, Bike, Palette, Truck, Route as RouteIcon,
  MapPinned, Mountain, Zap, Cog, Users, CheckCircle2,
  CarFront, Crown, Star, Waves, Snowflake, Dumbbell, Ship, Plane,
  Caravan, Hourglass, Tag, Building2, Upload, TreePine, Radio, Paintbrush, MapPinCheck, Landmark, User,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import api, { mediaUrl } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { useSignupPrompt } from "@/context/SignupPromptContext";
import { Skeleton } from "@/components/Skeleton";

const ICONS = {
  Flame, Leaf, Bike, Palette, Truck, Route: RouteIcon, MapPinned, Mountain, Zap, Cog, Trophy,
  CarFront, Crown, Star, Waves, Snowflake, Dumbbell, Ship, Plane,
  Caravan, Hourglass, Tag, Building2, Upload, TreePine, Radio, Paintbrush, MapPinCheck, Landmark,
};

// Style-week marks for the style picker (accent = the challenge's celebration colour).
export const ChallengeTag = ({ testId }) => (
  <span data-testid={testId} className="rounded-full border border-accent/40 bg-card px-1.5 font-data text-fine text-accent">
    Challenge
  </span>
);

export const ChallengeDot = ({ testId }) => (
  <span data-testid={testId} aria-label="Has this week's challenge look" className="h-1.5 w-1.5 rounded-full bg-accent ring-2 ring-card" />
);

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
  const navigate = useNavigate();
  const face = c.picture ? (
    <img
      src={mediaUrl(c.picture)}
      alt={c.name}
      className="h-7 w-7 rounded-full border-2 border-card object-cover"
    />
  ) : (
    <span className="flex h-7 w-7 items-center justify-center rounded-full border-2 border-card bg-accent/20 font-fredoka text-fine font-bold text-accent">
      {c.private ? <User className="icon-sm" /> : (c.name || "?").charAt(0).toUpperCase()}
    </span>
  );
  if (!c.user_id) return <span title={`${c.name} · ${c.value}`} data-testid="challenge-contributor-private">{face}</span>;
  return (
    <button type="button" title={`${c.name} · ${c.value} · View profile`} data-testid={`challenge-contributor-${c.user_id}`}
      onClick={() => navigate(`/u/${c.user_id}`)} className="relative transition-transform hover:z-10 hover:-translate-y-0.5">
      {face}
    </button>
  );
}

export default function WeeklyChallenge({ compact = false, className = "" }) {
  const { user } = useAuth();
  const { promptSignup } = useSignupPrompt();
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
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border-2 border-b-4 border-accent/40 bg-accent/10 text-accent">
            <Icon className="icon-xl" />
          </span>
          <div>
            <span className="font-data text-body text-accent">
              Weekly community challenge
            </span>
            <h3 data-testid="challenge-title" className="font-fredoka text-section font-bold leading-tight text-foreground">
              {data.title}
            </h3>
            <p className="mt-0.5 font-nunito text-body text-muted-foreground">{data.description}</p>
          </div>
        </div>
        <span
          data-testid="challenge-timeleft"
          className="hidden shrink-0 rounded-full border-2 border-border bg-card px-2.5 py-1 font-data text-fine text-muted-foreground sm:inline-block"
        >
          {timeLeft(data.ends_at)}
        </span>
      </div>

      {/* Progress */}
      <div className="mt-4">
        <div className="mb-1.5 flex items-end justify-between gap-2">
          <span className="font-data text-body text-foreground">
            <span data-testid="challenge-total">{data.total.toLocaleString()}</span>
            <span className="text-muted-foreground"> / {data.target.toLocaleString()} {data.unit}</span>
          </span>
          {data.completed ? (
            <span
              data-testid="challenge-complete"
              className="flex items-center gap-1 font-fredoka text-body font-bold text-success"
            >
              <CheckCircle2 className="icon-md" /> Goal smashed!
            </span>
          ) : (
            <span className="font-data text-body text-accent">{data.percent}%</span>
          )}
        </div>
        <div className="h-3 w-full overflow-hidden rounded-full border-2 border-border bg-muted">
          <div
            data-testid="challenge-progress-bar"
            className={`h-full rounded-full transition-[width] duration-700 ${
              data.completed ? "bg-success" : "bg-primary"
            }`}
            style={{ width: `${Math.max(data.percent, 3)}%` }}
          />
        </div>
      </div>

      {/* Footer: your contribution + contributors */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        {isReal ? (
          <div className="flex flex-wrap items-center gap-2">
            <span
              data-testid="challenge-me"
              className="rounded-full border-2 border-accent/40 bg-accent/10 px-3 py-1 font-fredoka text-detail font-semibold text-accent"
            >
              You've added {data.me.toLocaleString()} {data.me === 1 ? data.unit.replace(/s$/, "") : data.unit}
            </span>
            {data.xp_reward > 0 && (
              <span
                data-testid="challenge-xp"
                className="flex items-center gap-1 rounded-full border-2 border-border bg-card px-2.5 py-1 font-data text-fine text-muted-foreground"
              >
                {data.xp_earned && <CheckCircle2 className="icon-sm text-success" />}
                {data.xp_earned ? `+${data.xp_reward} XP earned this week` : `+${data.xp_reward} XP for contributing`}
              </span>
            )}
          </div>
        ) : (
          <button
            type="button"
            data-testid="challenge-guest-signup"
            onClick={() => promptSignup("Create a free account to join the weekly challenge and climb the board.")}
            className="btn-primary-cozy btn-sm"
          >
            Create free account
          </button>
        )}
        {data.contributors.length > 0 && (
          <div className="flex items-center gap-2" data-testid="challenge-contributors">
            <Users className="icon-sm text-muted-foreground" />
            <div className="flex -space-x-2">
              {data.contributors.map((c, i) => (
                <Avatar key={c.user_id || `private-${i}`} c={c} />
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
