import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Car, Lock, MapPin, CalendarDays, Ruler, Clock, Flame } from "lucide-react";
import { CardTitle, CardDetails, CardDetail, CardPills, CardFooter, InfoPill, CARD_ACTION_CLASS } from "@/components/InfoBlocks";
import RoutePreview from "@/components/RoutePreview";
import ReactionBar from "@/components/ReactionBar";
import CardCredit from "@/components/CardCredit";
import { RouteTagChips } from "@/components/RouteTags";
import {
  formatDistance, formatDuration, formatTemp, weatherIcon,
} from "@/lib/routeUtils";
import RelativeDate from "@/components/RelativeDate";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import { useAuth } from "@/context/AuthContext";
import CommentCount from "@/components/CommentCount";

// Non-flipping route card. The whole card opens the route detail (bottom drawer
// on mobile, full page on larger viewports). The front shows the OSM minimap
// plus route stats, date and weather. In the Global Feed (showDriver) it also
// shows the driver.
export default function RouteCard({ r, showDriver = false, showReactions = false, origin, hint = false }) {
  const navigate = useNavigate();
  const { openRoute } = useRouteDrawer();
  const [tilt, setTilt] = useState(hint);
  const WeatherIcon = weatherIcon(r.weather?.icon);
  const isPublic = r.visibility === "public";
  const { user } = useAuth();
  const isOwner = !!user && user.user_id === r.user_id;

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
      className={`card-cozy group flex h-full cursor-pointer flex-col overflow-hidden p-0 transition-transform duration-200 hover:-translate-y-1 ${
        tilt ? "animate-hint-tilt-flat" : ""
      }`}
    >
      {/* Minimap */}
      <div className="relative h-36 w-full overflow-hidden bg-muted">
        <RoutePreview path={r.path} className="h-full w-full" />
      </div>

      {/* Details: title → lines → pills → Map → footer, like the route info page */}
      <div className="flex flex-1 flex-col gap-2 p-3">
        <CardTitle truncate>{r.name}</CardTitle>
        <CardDetails testid={`route-summary-${r.id}`}>
          <CardDetail icon={CalendarDays}>
            Driven{" "}
            <RelativeDate iso={r.driven_at || r.created_at} dateOnly testid={`route-date-${r.id}`} className="text-secondary hover:text-foreground" />
          </CardDetail>
          {r.vehicle && (
            <CardDetail icon={Car} testid={`route-vehicle-${r.id}`}>Driven in <span className="font-semibold">{r.vehicle.make} {r.vehicle.model}</span></CardDetail>
          )}
        </CardDetails>

        <CardPills testid={`route-pills-${r.id}`}>
          {!isPublic && <InfoPill testid={`route-private-${r.id}`} size="sm" icon={Lock}>Private</InfoPill>}
          {r.distance_km != null && <InfoPill testid={`route-distance-${r.id}`} size="sm" icon={Ruler}>{formatDistance(r.distance_km)}</InfoPill>}
          {r.duration_sec != null && <InfoPill testid={`route-duration-${r.id}`} size="sm" icon={Clock}>{formatDuration(r.duration_sec)}</InfoPill>}
          {r.weather?.temp_c != null && (
            <InfoPill testid={`route-weather-${r.id}`} size="sm" icon={WeatherIcon}>
              <span>{formatTemp(r.weather.temp_c)}</span>{r.weather.label ? ` · ${r.weather.label}` : ""}
            </InfoPill>
          )}
          {r.trending_rank && <InfoPill testid={`route-trending-${r.id}`} size="sm" tone="route" icon={Flame}>#{r.trending_rank} trending</InfoPill>}
        </CardPills>

        {r.tags?.length > 0 && <RouteTagChips tags={r.tags} />}

        {(isPublic || isOwner) && r.path?.[0] && (
          <div>
            <button
              type="button"
              data-testid={`route-view-map-${r.id}`}
              onClick={(e) => { e.stopPropagation(); navigate(`/map?lat=${r.path[0].lat}&lng=${r.path[0].lng}&rid=${r.id}`); }}
              className={CARD_ACTION_CLASS}
            >
              <MapPin className="h-3.5 w-3.5 text-primary" /> Map
            </button>
          </div>
        )}

        {!showDriver && !showReactions && (
          <CommentCount count={r.comment_count} targetType="route" targetId={r.id} testid={`route-comments-${r.id}`}
            wrapClassName="mt-auto flex justify-end border-t-2 border-dashed border-border pt-2" />
        )}
        {(showDriver || showReactions) && (
          <CardFooter>
            {showDriver ? (
              <CardCredit userId={r.user_id} name={r.user_name} picture={r.user_picture}
                frame={r.user_avatar_frame} label="Driven by" testid={`route-driver-${r.id}`} />
            ) : <span />}
            <div className="flex items-center gap-2">
              <CommentCount count={r.comment_count} targetType="route" targetId={r.id} testid={`route-comments-${r.id}`} />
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
          </CardFooter>
        )}
      </div>
    </div>
  );
}
