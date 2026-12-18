import { useState } from "react";
import { Lock, Route as RouteIcon, Info, MapPin } from "lucide-react";
import { CardTitle, CardDetails, CardDetail, CardPills, CardFooter, InfoPill, INFO_DATE_CLASS, INFO_INLINE_ICON_CLASS } from "@/components/InfoBlocks";
import RoutePreview from "@/components/RoutePreview";
import ReactionBar from "@/components/ReactionBar";
import CardCredit from "@/components/CardCredit";
import { routeStatParts } from "@/lib/routeUtils";
import RelativeDate from "@/components/RelativeDate";
import { useRouteDrawer } from "@/context/RouteDrawerContext";
import CommentCount from "@/components/CommentCount";

// Non-flipping route card. The whole card opens the route detail (bottom drawer
// on mobile, full page on larger viewports). The front shows the OSM minimap
// plus a distance · time · weather line and the "Driven (date) · place" line. In the Global Feed (showDriver) it also
// shows the driver.
export default function RouteCard({ r, showDriver = false, showReactions = false, origin, hint = false }) {
  const { openRoute } = useRouteDrawer();
  const [tilt, setTilt] = useState(hint);
  const isPublic = r.visibility === "public";
  const stats = routeStatParts(r);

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

      {/* Details: title → lines → Private pill → footer, like the route info page */}
      <div className="flex flex-1 flex-col gap-2 p-3">
        <CardTitle truncate>{r.name}</CardTitle>
        <CardDetails testid={`route-summary-${r.id}`}>
          {stats.length > 0 && (
            <CardDetail icon={Info} testid={`route-stats-${r.id}`}>
              {stats.map(([k, v], i) => (
                <span key={k} data-testid={`route-${k}-${r.id}`}>{i ? " · " : ""}{v}</span>
              ))}
            </CardDetail>
          )}
          <CardDetail icon={RouteIcon}>
            Driven{" "}
            <RelativeDate iso={r.driven_at || r.created_at} dateOnly testid={`route-date-${r.id}`} className={INFO_DATE_CLASS} />
            {r.place_name && <>{" · "}<span data-testid={`route-place-${r.id}`}><MapPin className={INFO_INLINE_ICON_CLASS} />{r.place_name}</span></>}
          </CardDetail>
        </CardDetails>

        {!isPublic && (
          <CardPills testid={`route-pills-${r.id}`}>
            <InfoPill testid={`route-private-${r.id}`} size="sm" icon={Lock}>Private</InfoPill>
          </CardPills>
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
