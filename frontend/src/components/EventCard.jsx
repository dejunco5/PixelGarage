import { Star, MapPin, Users, Repeat, Lock, Camera, Heart, Calendar } from "lucide-react";
import { CardTitle, CardDetails, CardDetail, CardPills, CardFooter, CardPerson, InfoPill } from "@/components/InfoBlocks";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";
import { mediaUrl } from "@/lib/api";
import { eventDateBadge, eventTime, fmtDistanceAway, eventStart, recurrenceLabel, eventTypeIcon } from "@/lib/eventUtils";
import CommentCount from "@/components/CommentCount";

// "Live" pill (pulsing dot) — same on event cards and the event info page.
export function LivePill({ testid, size = "sm" }) {
  return (
    <InfoPill size={size} tone="primary" testid={testid}>
      <span className="relative flex h-1.5 w-1.5">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary opacity-75" />
        <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-primary" />
      </span>
      Live
    </InfoPill>
  );
}

export default function EventCard({ event, distanceKm, onOpen, onToggleInterested, busy }) {
  const store = useReactionStore();
  const hearts = (store?.map[reactionKey("event", event.id)]?.counts || event.reactions)?.heart ?? 0;
  const past = event.is_past;
  const start = eventStart(event);
  const TypeIcon = eventTypeIcon(event.type);
  return (
    <button
      type="button"
      data-testid={`event-card-${event.id}`}
      onClick={() => onOpen(event)}
      className="card-cozy group relative flex h-full w-full flex-col overflow-hidden p-0 text-left transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="relative flex h-36 w-full items-center justify-center overflow-hidden bg-muted" data-testid={`event-cover-${event.id}`}>
        {event.cover_image ? (
          <img src={mediaUrl(event.cover_image)} alt="" loading="lazy" className="h-full w-full object-cover" />
        ) : (
          <span data-testid={`event-cover-placeholder-${event.id}`} aria-hidden="true" className="h-full w-full"
            style={{ backgroundImage: "repeating-linear-gradient(135deg, hsl(var(--primary) / 0.10) 0 12px, transparent 12px 24px)" }} />
        )}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <CardTitle>{event.title}</CardTitle>
        <CardDetails testid={`event-summary-${event.id}`}>
          <CardDetail icon={Calendar}>
            <span className="text-secondary">{eventDateBadge(start, event.event_tz)}</span> · {eventTime(start, event.event_tz)}
          </CardDetail>
          <CardDetail icon={MapPin}>
            {event.location?.name}
            {distanceKm != null && <span className="text-foreground/70"> · {fmtDistanceAway(distanceKm)}</span>}
          </CardDetail>
        </CardDetails>
        <CardPills testid={`event-pills-${event.id}`}>
          <InfoPill size="sm" tone="primary" icon={TypeIcon} testid={`event-type-${event.id}`}>{event.type}</InfoPill>
          {past && <InfoPill size="sm" testid={`event-ended-${event.id}`}>Ended</InfoPill>}
          {event.is_happening && !past && <LivePill testid={`event-live-${event.id}`} />}
          {event.is_recurring && (
            <InfoPill size="sm" tone="primary" icon={Repeat} testid={`event-recurring-${event.id}`}>{recurrenceLabel(event.recurrence)}</InfoPill>
          )}
          {event.visibility === "private" && <InfoPill size="sm" icon={Lock} testid={`event-private-${event.id}`}>Private</InfoPill>}
        </CardPills>
        {past && (event.recap_photos?.length > 0 || event.host_recap?.note) && (
          <div data-testid={`event-recap-${event.id}`} className="mt-1">
            <p className="mb-1 font-vt323 text-[12px] uppercase tracking-wider text-secondary">{event.host_recap ? "Host recap" : "Recap"}</p>
            {event.host_recap?.note && (
              <p data-testid={`event-host-recap-note-${event.id}`} className="mb-1.5 line-clamp-2 font-nunito text-xs italic text-foreground/80">{event.host_recap.note}</p>
            )}
            <div className="grid grid-cols-4 gap-1.5">
              {event.recap_photos.map((p, i) => (
                <div key={p.id} className="relative aspect-square overflow-hidden rounded-lg border-2 border-border bg-muted">
                  <img src={mediaUrl(p.image)} alt="" loading="lazy" className="h-full w-full object-cover" />
                  {i === 3 && event.photo_count > 4 && (
                    <span className="absolute inset-0 flex items-center justify-center bg-black/55 font-fredoka text-sm font-bold text-white">+{event.photo_count - 4}</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
        {event.description && (
          <p className="line-clamp-2 font-nunito text-xs text-foreground/80">{event.description}</p>
        )}

        <CardFooter>
          <span className="flex min-w-0 items-center gap-1.5" data-testid={`event-host-${event.id}`}>
            <CardPerson label="Hosted by" name={event.creator_name || "A driver"} picture={event.creator_picture} frame={event.creator_avatar_frame} />
          </span>
          <span className="flex shrink-0 items-center gap-2">
            <CommentCount count={event.comment_count} targetType="event" targetId={event.id} testid={`event-comments-${event.id}`} />
            {event.photo_count > 0 && (
              <span data-testid={`event-photo-count-${event.id}`} className="flex items-center gap-1 font-vt323 text-[13px] text-muted-foreground">
                <Camera className="h-3.5 w-3.5" /> {event.photo_count}
              </span>
            )}
            <span data-testid={`event-heart-count-${event.id}`} title="Hearts" className="flex items-center gap-1 font-vt323 text-[13px] text-muted-foreground">
              <Heart className="h-3.5 w-3.5" /> {hearts}
            </span>
            <span data-testid={`event-interested-count-${event.id}`} title="Interested" className="flex items-center gap-1 font-vt323 text-[13px] text-muted-foreground">
              <Users className="h-3.5 w-3.5" /> {event.interested_count ?? 0}
            </span>
            <span
              role="button"
              tabIndex={0}
              data-testid={`event-interested-${event.id}`}
              onClick={(e) => { e.stopPropagation(); if (!busy) onToggleInterested(event); }}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); onToggleInterested(event); } }}
              aria-pressed={Boolean(event.is_interested)}
              className="btn-pill-cozy gap-1.5 px-3 py-1.5 text-xs"
            >
              <Star className={`h-3.5 w-3.5 text-primary ${event.is_interested ? "fill-current" : ""}`} />
              {event.is_interested ? "Interested" : "Interested?"}
            </span>
          </span>
        </CardFooter>
      </div>
    </button>
  );
}
