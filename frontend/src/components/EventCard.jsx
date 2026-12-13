import { Star, MapPin, Users, Calendar, Repeat, User } from "lucide-react";
import { mediaUrl } from "@/lib/api";
import { eventDateBadge, eventTime, fmtDistanceAway, eventStart, recurrenceLabel, eventTypeIcon } from "@/lib/eventUtils";

export default function EventCard({ event, distanceKm, onOpen, onToggleInterested, busy }) {
  const past = event.is_past;
  const start = eventStart(event);
  const TypeIcon = eventTypeIcon(event.type);
  return (
    <button
      type="button"
      data-testid={`event-card-${event.id}`}
      onClick={() => onOpen(event)}
      className="group relative w-full overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card p-0 text-left shadow-[4px_4px_0_0_hsl(var(--foreground)/0.1)] transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="flex items-center justify-between gap-2 border-b-2 border-foreground/10 bg-muted/40 px-4 py-2">
        <span
          className="inline-flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-[0.15em]"
          style={{ color: "hsl(var(--event-pin))" }}
        >
          <TypeIcon className="h-3.5 w-3.5" style={{ color: "hsl(var(--event-pin))" }} />
          {event.type}
        </span>
        <span className="flex items-center gap-1.5 font-vt323 text-[11px] uppercase tracking-widest text-muted-foreground">
          <Calendar className="h-3.5 w-3.5" /> {eventDateBadge(start, event.event_tz)} · {eventTime(start, event.event_tz)}
        </span>
      </div>

      <div className="p-4">
        <h3 className="font-fredoka text-lg font-bold leading-tight text-foreground">
          {event.title}
          {past && (
            <span className="ml-2 rounded-full border border-border bg-muted px-2 py-0.5 align-middle font-vt323 text-[10px] uppercase tracking-widest text-muted-foreground">
              Ended
            </span>
          )}
          {event.is_happening && !past && (
            <span data-testid={`event-live-${event.id}`} className="ml-2 inline-flex items-center gap-1 rounded-full border border-primary/50 bg-primary/10 px-2 py-0.5 align-middle font-vt323 text-[10px] uppercase tracking-widest text-primary">
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary opacity-75" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-primary" />
              </span>
              Live
            </span>
          )}
        </h3>
        {event.is_recurring && (
          <span
            data-testid={`event-recurring-${event.id}`}
            className="mt-1.5 inline-flex items-center gap-1 rounded-full border-2 border-primary/40 bg-primary/10 px-2 py-0.5 font-fredoka text-[11px] font-semibold text-primary"
          >
            <Repeat className="h-3 w-3" /> {recurrenceLabel(event.recurrence)}
          </span>
        )}
        <p className="mt-1.5 flex items-center gap-1.5 font-nunito text-sm text-muted-foreground">
          <MapPin className="h-3.5 w-3.5 shrink-0 text-primary" />
          <span className="truncate">{event.location?.name}</span>
          {distanceKm != null && <span className="shrink-0 text-foreground/70">· {fmtDistanceAway(distanceKm)}</span>}
        </p>
        {event.location?.address && (
          <p className="mt-0.5 truncate pl-5 font-nunito text-xs text-foreground/60">{event.location.address}</p>
        )}
        {event.description && (
          <p className="mt-2 line-clamp-2 font-nunito text-sm text-foreground/80">{event.description}</p>
        )}

        <div className="mt-3 flex items-center justify-between gap-2 border-t-2 border-dashed border-border pt-2">
          <span className="flex min-w-0 items-center gap-1.5" data-testid={`event-host-${event.id}`}>
            {event.creator_picture ? (
              <img src={mediaUrl(event.creator_picture)} alt="" className="h-6 w-6 shrink-0 rounded-full object-cover" />
            ) : (
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary"><User className="h-3.5 w-3.5" /></span>
            )}
            <span className="truncate font-fredoka text-xs font-semibold text-foreground">{event.creator_name || "A driver"}</span>
          </span>
          <span className="flex shrink-0 items-center gap-2">
          <span className="flex items-center gap-1 font-nunito text-xs text-muted-foreground">
            <Users className="h-3.5 w-3.5" /> {event.interested_count}
          </span>
          <span
            role="button"
            tabIndex={0}
            data-testid={`event-interested-${event.id}`}
            onClick={(e) => { e.stopPropagation(); if (!busy) onToggleInterested(event); }}
            onKeyDown={(e) => { if (e.key === "Enter") { e.stopPropagation(); onToggleInterested(event); } }}
            className={`btn-toggle-cozy gap-1.5 px-3 py-1.5 text-xs${event.is_interested ? " is-on" : ""}`}
          >
            <Star className={`h-3.5 w-3.5 ${event.is_interested ? "fill-current" : ""}`} />
            {event.is_interested ? "Interested" : "Interested?"}
          </span>
          </span>
        </div>
      </div>
    </button>
  );
}
