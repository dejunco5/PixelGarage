import { Star, MapPin, Users, Repeat, User, Lock, Camera, Heart } from "lucide-react";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";
import { mediaUrl } from "@/lib/api";
import { eventDateBadge, eventTime, fmtDistanceAway, eventStart, recurrenceLabel, eventTypeIcon } from "@/lib/eventUtils";
import CommentCount from "@/components/CommentCount";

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
      className="card-cozy group relative flex w-full flex-col overflow-hidden p-0 text-left transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="relative flex h-36 w-full items-center justify-center overflow-hidden bg-muted" data-testid={`event-cover-${event.id}`}>
        {event.cover_image ? (
          <img src={mediaUrl(event.cover_image)} alt="" loading="lazy" className="h-full w-full object-cover" />
        ) : (
          <TypeIcon className="h-12 w-12 text-primary/40" />
        )}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <p className="font-fredoka text-base font-semibold leading-tight text-foreground">{event.title}</p>
        <p className="flex flex-wrap items-center gap-x-1.5 font-vt323 text-[13px] uppercase tracking-wider text-muted-foreground" data-testid={`event-summary-${event.id}`}>
          <span className="text-secondary">{eventDateBadge(start, event.event_tz)}</span>
          <span>· {eventTime(start, event.event_tz)}</span>
          <span className="inline-flex items-center gap-1">· <TypeIcon className="h-3.5 w-3.5 text-primary" /> {event.type}</span>
        </p>
        {(past || event.is_happening || event.is_recurring || event.visibility === "private") && (
          <div className="flex flex-wrap items-center gap-1.5" data-testid={`event-pills-${event.id}`}>
            {past && <span className="chip !py-0.5 text-xs">Ended</span>}
            {event.is_happening && !past && (
              <span data-testid={`event-live-${event.id}`} className="chip !py-0.5 text-xs text-primary">
                <span className="relative flex h-1.5 w-1.5">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary opacity-75" />
                  <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-primary" />
                </span>
                Live
              </span>
            )}
            {event.is_recurring && (
              <span data-testid={`event-recurring-${event.id}`} className="chip !py-0.5 text-xs text-primary">
                <Repeat className="h-3 w-3" /> {recurrenceLabel(event.recurrence)}
              </span>
            )}
            {event.visibility === "private" && (
              <span data-testid={`event-private-${event.id}`} className="chip !py-0.5 text-xs"><Lock className="h-3 w-3" /> Private</span>
            )}
          </div>
        )}
        <p className="flex items-center gap-1.5 font-nunito text-sm text-muted-foreground">
          <MapPin className="h-3.5 w-3.5 shrink-0 text-primary" />
          <span className="truncate">{event.location?.name}</span>
          {distanceKm != null && <span className="shrink-0 text-foreground/70">· {fmtDistanceAway(distanceKm)}</span>}
        </p>
        {event.location?.address && (
          <p className="mt-0.5 truncate pl-5 font-nunito text-xs text-foreground/60">{event.location.address}</p>
        )}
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
          <p className="mt-2 line-clamp-2 font-nunito text-sm text-foreground/80">{event.description}</p>
        )}

        <div className="mt-auto flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
          <span className="flex min-w-0 items-center gap-1.5" data-testid={`event-host-${event.id}`}>
            {event.creator_picture ? (
              <img src={mediaUrl(event.creator_picture)} alt="" className="h-6 w-6 shrink-0 rounded-full object-cover" />
            ) : (
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary"><User className="h-3.5 w-3.5" /></span>
            )}
            <span className="truncate font-fredoka text-xs font-semibold text-foreground">{event.creator_name || "A driver"}</span>
          </span>
          <span className="flex shrink-0 items-center gap-2">
          <CommentCount count={event.comment_count} targetType="event" targetId={event.id} testid={`event-comments-${event.id}`} />
          {event.photo_count > 0 && (
            <span data-testid={`event-photo-count-${event.id}`} className="flex items-center gap-1 font-nunito text-xs text-muted-foreground">
              <Camera className="h-3.5 w-3.5" /> {event.photo_count}
            </span>
          )}
          <span className="flex items-center gap-1 font-nunito text-xs text-muted-foreground">
            <Users className="h-3.5 w-3.5" /> {event.interested_count}
          </span>
          <span data-testid={`event-heart-count-${event.id}`} title="Hearts" className="flex items-center gap-1 font-nunito text-xs text-muted-foreground">
            <Heart className="h-3.5 w-3.5" /> {hearts}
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
        </div>
      </div>
    </button>
  );
}
