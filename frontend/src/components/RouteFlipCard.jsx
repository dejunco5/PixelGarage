import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Route as RouteIcon, RotateCw, Clock, MapPin, User, Car,
  Globe, Lock, Thermometer, ArrowRight,
} from "lucide-react";
import RoutePreview from "@/components/RoutePreview";
import { formatDistance, formatDuration, formatDrivenDate, formatTemp } from "@/lib/routeUtils";

export default function RouteFlipCard({ r, showDriver = false }) {
  const [flipped, setFlipped] = useState(false);
  const navigate = useNavigate();

  return (
    <div
      data-testid={`route-card-${r.id}`}
      className="[perspective:1400px]"
      onClick={() => setFlipped((f) => !f)}
    >
      <div
        className="relative h-72 w-full cursor-pointer transition-transform duration-500 [transform-style:preserve-3d]"
        style={{ transform: flipped ? "rotateY(180deg)" : "rotateY(0deg)" }}
      >
        {/* FRONT */}
        <div className="card-cozy absolute inset-0 flex flex-col overflow-hidden p-0 [backface-visibility:hidden]">
          <div className="relative flex aspect-video items-center justify-center overflow-hidden bg-muted p-2">
            <RoutePreview path={r.path} className="h-full w-full" />
            <span
              className={`absolute right-2 top-2 flex items-center gap-1 rounded-full border-2 px-2 py-0.5 font-fredoka text-[11px] font-semibold ${
                r.visibility === "public"
                  ? "border-primary/40 bg-primary/10 text-primary"
                  : "border-border bg-card text-muted-foreground"
              }`}
            >
              {r.visibility === "public" ? <Globe className="h-3 w-3" /> : <Lock className="h-3 w-3" />}
              {r.visibility === "public" ? "Public" : "Unlisted"}
            </span>
          </div>
          <div className="flex flex-1 items-start justify-between p-3">
            <div className="flex min-w-0 flex-col gap-1">
              <p className="truncate font-fredoka text-base font-semibold text-foreground">{r.name}</p>
              <p className="flex items-center gap-2 font-vt323 text-sm uppercase tracking-wider text-muted-foreground">
                <RouteIcon className="h-3.5 w-3.5 text-primary" /> {formatDistance(r.distance_km)}
                {r.duration_sec != null && <> · {formatDuration(r.duration_sec)}</>}
              </p>
            </div>
            <span
              data-testid={`route-flip-${r.id}`}
              className="flex shrink-0 items-center gap-1 font-vt323 text-xs uppercase tracking-wider text-muted-foreground"
            >
              <RotateCw className="h-3.5 w-3.5" /> flip
            </span>
          </div>
        </div>

        {/* BACK */}
        <div className="card-cozy absolute inset-0 flex flex-col gap-3 p-4 [backface-visibility:hidden] [transform:rotateY(180deg)]">
          <p className="truncate font-fredoka text-base font-bold text-foreground">{r.name}</p>
          <div className="flex flex-col gap-2 font-nunito text-sm text-muted-foreground">
            <span className="flex items-center gap-2">
              <RouteIcon className="h-4 w-4 text-primary" />
              <span className="font-semibold text-foreground">{formatDistance(r.distance_km)}</span>
              {r.duration_sec != null && (
                <>
                  <Clock className="ml-1 h-4 w-4" /> {formatDuration(r.duration_sec)}
                </>
              )}
            </span>
            <span className="flex items-center gap-2">
              <MapPin className="h-4 w-4" /> {formatDrivenDate(r.driven_at)}
            </span>
            {r.weather?.temp_c != null && (
              <span className="flex items-center gap-2">
                <Thermometer className="h-4 w-4" /> {formatTemp(r.weather.temp_c)}
              </span>
            )}
            {r.vehicle && (
              <span className="flex items-center gap-2">
                <Car className="h-4 w-4" /> {r.vehicle.make} {r.vehicle.model}
              </span>
            )}
          </div>

          <div className="mt-auto flex items-center justify-between gap-2">
            {showDriver ? (
              <button
                data-testid={`route-driver-${r.id}`}
                onClick={(e) => {
                  e.stopPropagation();
                  if (r.user_id) navigate(`/u/${r.user_id}`);
                }}
                disabled={!r.user_id}
                className="flex min-w-0 items-center gap-2 text-left disabled:cursor-default"
              >
                {r.user_picture ? (
                  <img src={r.user_picture} alt="" className="h-8 w-8 shrink-0 rounded-full object-cover" />
                ) : (
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
                    <User className="h-4 w-4" />
                  </span>
                )}
                <span className="min-w-0">
                  <span className="block font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground">
                    Driven by
                  </span>
                  <span className="block truncate font-fredoka text-xs font-semibold text-foreground hover:text-primary">
                    {r.user_name || "Anon"}
                  </span>
                </span>
              </button>
            ) : (
              <span />
            )}
            <Link
              to={`/routes/${r.id}`}
              data-testid={`route-view-${r.id}`}
              onClick={(e) => e.stopPropagation()}
              className="flex shrink-0 items-center gap-1 font-fredoka text-xs font-semibold text-primary hover:opacity-70"
            >
              View route <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
