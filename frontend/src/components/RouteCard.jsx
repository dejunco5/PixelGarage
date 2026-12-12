import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Route as RouteIcon, Clock, CalendarDays, User, Car, Globe, Lock, EyeOff, MapPinned, Trash2,
} from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { FRAME_CLASS } from "@/lib/frames";
import RoutePreview from "@/components/RoutePreview";
import ReactionBar from "@/components/ReactionBar";
import { RouteTagChips } from "@/components/RouteTags";
import {
  formatDistance, formatDuration, formatTemp, weatherIcon,
} from "@/lib/routeUtils";
import RelativeDate from "@/components/RelativeDate";
import { useConfirm } from "@/context/ConfirmContext";
import { useRouteDrawer } from "@/context/RouteDrawerContext";

// Non-flipping route card. The whole card opens the route detail (bottom drawer
// on mobile, full page on larger viewports). The front shows the OSM minimap
// plus route stats, date and weather. In the Global Feed (showDriver) it also
// shows the driver.
export default function RouteCard({ r, showDriver = false, showReactions = false, origin, hint = false, onDelete }) {
  const navigate = useNavigate();
  const confirm = useConfirm();
  const { openRoute } = useRouteDrawer();
  const [tilt, setTilt] = useState(hint);
  const WeatherIcon = weatherIcon(r.weather?.icon);
  const isPublic = r.visibility === "public";

  return (
    <div
      data-testid={`route-card-${r.id}`}
      role="button"
      tabIndex={0}
      onClick={() => {
        setTilt(false);
        openRoute(r.id, { from: origin });
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setTilt(false);
          openRoute(r.id, { from: origin });
        }
      }}
      className={`card-cozy group flex cursor-pointer flex-col overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1 ${
        tilt ? "animate-hint-tilt-flat" : ""
      }`}
    >
      {/* Minimap */}
      <div className="relative h-36 w-full overflow-hidden bg-muted">
        <RoutePreview path={r.path} className="h-full w-full" />
        {isPublic && r.path?.[0] && (
          <button
            data-testid={`route-view-map-${r.id}`}
            title="View on map"
            onClick={(e) => {
              e.stopPropagation();
              navigate(`/map?lat=${r.path[0].lat}&lng=${r.path[0].lng}&rid=${r.id}`);
            }}
            className="absolute left-2 top-2 z-[500] flex h-7 w-7 items-center justify-center rounded-full border-2 border-border bg-card text-primary transition-transform hover:bg-muted active:scale-95"
          >
            <MapPinned className="h-3.5 w-3.5" />
          </button>
        )}
        <span
          className={`absolute right-2 top-2 z-[500] flex items-center gap-1 rounded-full border-2 px-2 py-0.5 font-fredoka text-[11px] font-semibold ${
            isPublic
              ? "border-primary/40 bg-primary/10 text-primary"
              : "border-border bg-card text-muted-foreground"
          }`}
        >
          {isPublic ? <Globe className="h-3 w-3" /> : r.visibility === "private" ? <EyeOff className="h-3 w-3" /> : <Lock className="h-3 w-3" />}
          {isPublic ? "Public" : r.visibility === "private" ? "Private" : "Unlisted"}
        </span>
      </div>

      {/* Details */}
      <div className="flex flex-1 flex-col gap-2 p-3">
        <div className="flex items-start gap-2">
          <p className="min-w-0 flex-1 truncate font-fredoka text-base font-semibold text-foreground">{r.name}</p>
          {onDelete && (
            <button
              data-testid={`route-delete-${r.id}`}
              onClick={async (e) => {
                e.stopPropagation();
                const ok = await confirm({
                  title: "Delete this route?",
                  description: `“${r.name}” will be permanently deleted. This can't be undone.`,
                  confirmText: "Delete",
                });
                if (ok) onDelete(r.id);
              }}
              title="Delete route"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border-2 border-b-4 border-border bg-card text-foreground transition-all duration-150 hover:bg-destructive hover:text-destructive-foreground active:translate-y-1 active:border-b-2"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        <div className="flex flex-col gap-1.5 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground">
          <span className="flex items-center gap-2">
            <RouteIcon className="h-3.5 w-3.5 text-primary" />
            <span className="text-foreground">{formatDistance(r.distance_km)}</span>
            {r.duration_sec != null && (
              <>
                <Clock className="h-3.5 w-3.5" /> {formatDuration(r.duration_sec)}
              </>
            )}
          </span>
          <span className="flex items-center gap-2">
            <CalendarDays className="h-3.5 w-3.5" />
            <RelativeDate
              iso={r.driven_at || r.created_at}
              dateOnly
              testid={`route-date-${r.id}`}
              className="hover:text-foreground"
            />
          </span>
          {r.weather?.temp_c != null && (
            <span className="flex items-center gap-2">
              <WeatherIcon className="h-3.5 w-3.5" /> {formatTemp(r.weather.temp_c)}
              {r.weather.label && <span className="normal-case">· {r.weather.label}</span>}
            </span>
          )}
          {r.vehicle && (
            <span className="flex items-center gap-2">
              <Car className="h-3.5 w-3.5" />
              <span className="normal-case">{r.vehicle.make} {r.vehicle.model}</span>
            </span>
          )}
        </div>

        {r.tags?.length > 0 && <RouteTagChips tags={r.tags} className="mt-0.5" />}

        {showDriver && (
          <button
            data-testid={`route-driver-${r.id}`}
            onClick={(e) => {
              e.stopPropagation();
              if (r.user_id) navigate(`/u/${r.user_id}`);
            }}
            disabled={!r.user_id}
            className="mt-auto flex min-w-0 items-center gap-2 pt-1 text-left disabled:cursor-default"
          >
            {r.user_picture ? (
              <img src={mediaUrl(r.user_picture)} alt="" className={`h-8 w-8 shrink-0 rounded-full object-cover ${FRAME_CLASS[r.user_avatar_frame] || ""}`} />
            ) : (
              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary ${FRAME_CLASS[r.user_avatar_frame] || ""}`}>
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
        )}

        {showReactions && (
          <div
            className="mt-2 flex justify-center border-t-2 border-dashed border-border pt-2.5"
          >
            <ReactionBar
              targetType="route"
              targetId={r.id}
              counts={r.reactions}
              myReaction={r.my_reaction}
              ownerId={r.user_id}
              testidPrefix={`route-${r.id}`}
            />
          </div>
        )}
      </div>
    </div>
  );
}
