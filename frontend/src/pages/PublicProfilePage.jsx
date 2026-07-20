import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Loader2, User, ArrowLeft, Star, MapPin, Layers, Route as RouteIcon,
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging, Compass, ShieldCheck,
  Flower, PartyPopper, Beer, Ghost, Clover, Sun, Gift, Moon, Palette, Globe,
} from "lucide-react";
import api from "@/lib/api";
import { tierColor } from "@/lib/badges";
import ProfileStandings from "@/components/ProfileStandings";
import TierPills from "@/components/TierPills";
import LicenseCard from "@/components/LicenseCard";
import { ringClass } from "@/lib/tier";

const ICONS = {
  Sparkles, Car, Gauge, Trophy, Crown, Warehouse, Heart, Flame, Cog, Zap, BatteryCharging, Compass,
  Flower, PartyPopper, Beer, Ghost, Clover, Sun, Gift, Moon, Palette, Globe,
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

      <LicenseCard
        testidPrefix="public"
        name={data.name}
        picture={data.picture}
        statusUser={data}
        bio={data.bio}
        dreamCar={data.dream_car}
        location={data.home_location?.name}
        userId={data.user_id}
        issued={data.created_at}
        expires={null}
        stats={[
          { label: "Vehicles", value: data.total_collected },
          { label: "Routes", value: data.routes_logged ?? 0 },
          { label: "Badges", value: data.badges?.length ?? 0 },
        ]}
      />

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
