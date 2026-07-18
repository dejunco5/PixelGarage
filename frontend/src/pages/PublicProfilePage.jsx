import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Loader2, User, ArrowLeft, Star, MapPin, Layers, Route as RouteIcon,
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging, Compass, ShieldCheck,
} from "lucide-react";
import api from "@/lib/api";
import { tierColor } from "@/lib/badges";
import ProfileStandings from "@/components/ProfileStandings";

const ICONS = {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging, Compass,
};

export default function PublicProfilePage() {
  const { userId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    setData(null);
    setNotFound(false);
    api
      .get(`/users/${userId}/public`)
      .then(({ data }) => setData(data))
      .catch(() => setNotFound(true));
  }, [userId]);

  if (notFound) {
    return (
      <div data-testid="public-profile-notfound" className="py-20 text-center">
        <p className="font-fredoka text-xl font-semibold text-foreground">Driver not found</p>
        <button onClick={() => navigate(-1)} className="btn-ghost-cozy mt-4 px-5 py-2.5">
          Go back
        </button>
      </div>
    );
  }
  if (!data) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div data-testid="public-profile-page">
      <button
        data-testid="public-back-btn"
        onClick={() => navigate(-1)}
        className="btn-ghost-cozy mb-6 flex items-center gap-2 px-4 py-2"
      >
        <ArrowLeft className="h-4 w-4" /> Back
      </button>

      <div className="flex flex-col items-center gap-4 text-center">
        {data.picture ? (
          <img
            data-testid="public-avatar"
            src={data.picture}
            alt="avatar"
            className="h-28 w-28 rounded-full object-cover"
          />
        ) : (
          <div className="flex h-28 w-28 items-center justify-center rounded-full bg-primary/15">
            <User className="h-14 w-14 text-primary" />
          </div>
        )}
        <div>
          <p className="font-vt323 text-lg uppercase tracking-widest text-secondary">driver</p>
          <h1
            data-testid="public-name"
            className="font-fredoka text-3xl font-bold tracking-tight text-foreground sm:text-4xl"
          >
            {data.name || "Driver"}
          </h1>
          {(data.is_admin || data.is_pro) && (
            <div className="mt-2 flex flex-wrap justify-center gap-2">
              {data.is_admin && (
                <span data-testid="public-admin-badge" className="inline-flex items-center gap-1 rounded-full border-2 border-secondary/50 bg-secondary/10 px-2.5 py-1 font-fredoka text-xs font-bold text-secondary">
                  <ShieldCheck className="h-3.5 w-3.5" /> Admin
                </span>
              )}
              {data.is_pro && (
                <span data-testid="public-pro-badge" className="inline-flex items-center gap-1 rounded-full border-2 border-primary/50 bg-primary/10 px-2.5 py-1 font-fredoka text-xs font-bold text-primary">
                  <Crown className="h-3.5 w-3.5" /> Pro
                </span>
              )}
            </div>
          )}
        </div>
        {data.bio && (
          <p
            data-testid="public-bio"
            className="max-w-xl font-nunito text-sm leading-relaxed text-foreground"
          >
            {data.bio}
          </p>
        )}
        <div className="flex flex-wrap justify-center gap-2">
          <span className="chip">
            <Layers className="h-3 w-3" /> {data.total_collected} collected
          </span>
          <span data-testid="public-routes-logged" className="chip">
            <RouteIcon className="h-3 w-3" /> {data.routes_logged ?? 0} logged
          </span>
          {data.dream_car?.make && (
            <span data-testid="public-dream-car" className="chip">
              <Star className="h-3 w-3" /> Dream car: {data.dream_car.make}
              {data.dream_car.model ? ` ${data.dream_car.model}` : ""}
            </span>
          )}
          {data.home_location?.name && (
            <span data-testid="public-home" className="chip">
              <MapPin className="h-3 w-3" /> Garage Location: {data.home_location.name}
            </span>
          )}
        </div>
      </div>

      <div className="mt-10">
        <ProfileStandings userId={userId} isSelf={false} />
      </div>

      {/* Owned rides (small sprites) */}
      {data.owned_vehicles?.length > 0 && (
        <div className="mt-10">
          <p className="mb-3 text-center font-vt323 text-lg uppercase tracking-widest text-muted-foreground">
            owned rides
          </p>
          <div
            data-testid="public-owned-row"
            className="grid grid-cols-3 gap-4 sm:grid-cols-5 md:grid-cols-6"
          >
            {data.owned_vehicles.map((v) => (
              <div
                key={v.id}
                data-testid={`public-owned-${v.id}`}
                className="flex flex-col items-center gap-1.5"
                title={`${v.make} ${v.model}`}
              >
                <div className="card-cozy aspect-square w-full overflow-hidden p-1">
                  <img
                    src={v.sprite_image}
                    alt={`${v.make} ${v.model}`}
                    className="h-full w-full object-contain"
                  />
                </div>
                <span className="w-full truncate text-center font-vt323 text-xs uppercase leading-tight tracking-wider text-muted-foreground">
                  {v.make} {v.model}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Badges as a simple row */}
      <div className="mt-10">
        <p className="mb-3 text-center font-vt323 text-lg uppercase tracking-widest text-muted-foreground">
          badges
        </p>
        {data.badges.length === 0 ? (
          <p className="text-center font-nunito text-sm text-muted-foreground">
            No badges earned yet — plenty of road ahead.
          </p>
        ) : (
          <div
            data-testid="public-badges-row"
            className="flex flex-wrap items-start justify-center gap-5"
          >
            {data.badges.map((b) => {
              const Icon = ICONS[b.icon] || Sparkles;
              const color = tierColor(b.tier);
              return (
                <div
                  key={b.id}
                  data-testid={`public-badge-${b.id}`}
                  className="flex w-20 flex-col items-center gap-1.5 text-center"
                  title={b.description}
                >
                  <div
                    className="flex h-14 w-14 items-center justify-center rounded-full border-2"
                    style={{ borderColor: color, background: `${color}22`, color }}
                  >
                    <Icon className="h-7 w-7" />
                  </div>
                  <span className="font-vt323 text-sm uppercase leading-tight tracking-wider text-foreground">
                    {b.name}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
