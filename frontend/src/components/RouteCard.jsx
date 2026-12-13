import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Car, Lock, MapPinned, Trash2,
} from "lucide-react";
import RoutePreview from "@/components/RoutePreview";
import ReactionBar from "@/components/ReactionBar";
import CardCredit from "@/components/CardCredit";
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
        if (e.target !== e.currentTarget) return; // let the Map and reaction buttons handle their own keys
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

        <p className="flex flex-wrap items-center gap-x-1.5 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground" data-testid={`route-summary-${r.id}`}>
          <span className="text-foreground">{formatDistance(r.distance_km)}</span>
          {r.duration_sec != null && <span>· {formatDuration(r.duration_sec)}</span>}
          <span>·</span>
          <RelativeDate iso={r.driven_at || r.created_at} dateOnly testid={`route-date-${r.id}`} className="hover:text-foreground" />
        </p>

        <div className="flex flex-wrap items-center gap-1.5" data-testid={`route-pills-${r.id}`}>
          {!isPublic && (
            <span className="chip !py-0.5 text-xs" data-testid={`route-private-${r.id}`}><Lock className="h-3 w-3" /> Private</span>
          )}
          {r.vehicle && (
            <span className="chip !py-0.5 text-xs normal-case"><Car className="h-3 w-3" /> {r.vehicle.make} {r.vehicle.model}</span>
          )}
          {r.weather?.temp_c != null && (
            <span className="chip !py-0.5 text-xs"><WeatherIcon className="h-3 w-3" /> {formatTemp(r.weather.temp_c)}</span>
          )}
          {isPublic && r.path?.[0] && (
            <button
              data-testid={`route-view-map-${r.id}`}
              onClick={(e) => { e.stopPropagation(); navigate(`/map?lat=${r.path[0].lat}&lng=${r.path[0].lng}&rid=${r.id}`); }}
              className="chip !py-0.5 text-xs text-primary hover:bg-muted"
            >
              <MapPinned className="h-3 w-3" /> Map
            </button>
          )}
        </div>

        {r.tags?.length > 0 && <RouteTagChips tags={r.tags} />}

        {(showDriver || showReactions) && (
          <div className="mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
            {showDriver ? (
              <CardCredit userId={r.user_id} name={r.user_name} picture={r.user_picture}
                frame={r.user_avatar_frame} testid={`route-driver-${r.id}`} />
            ) : <span />}
            {showReactions && (
              <ReactionBar
                targetType="route"
                targetId={r.id}
                counts={r.reactions}
                myReaction={r.my_reaction}
                ownerId={r.user_id}
                testidPrefix={`route-${r.id}`}
              />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
