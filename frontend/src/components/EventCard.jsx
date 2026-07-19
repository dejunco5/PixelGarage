import { Star, MapPin, Users, Calendar } from "lucide-react";
import { eventDateBadge, eventTime, fmtMiles } from "@/lib/eventUtils";

export default function EventCard({ event, distanceKm, onOpen, onToggleInterested, busy }) {
  const past = event.is_past;
  return (
    <button
      type="button"
      data-testid={`event-card-${event.id}`}
      onClick={() => onOpen(event)}
      className="group relative w-full overflow-hidden rounded-2xl border-[3px] border-foreground/15 bg-card p-0 text-left shadow-[4px_4px_0_0_hsl(var(--foreground)/0.1)] transition-transform duration-150 hover:-translate-y-0.5"
    >
      <div className="flex items-center justify-between gap-2 border-b-2 border-foreground/10 bg-muted/40 px-4 py-2">
        <span
          className="inline-flex items-center gap-1.5 font-vt323 text-xs uppercase tracking-[0.15em]"
          style={{ color: "hsl(var(--event-pin))" }}
        >
          <span className="inline-block h-2.5 w-2.5 rotate-45 rounded-[2px]" style={{ background: "hsl(var(--event-pin))" }} />
          {event.type}
        </span>
        <span className="flex items-center gap-1.5 font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
          <Calendar className="h-3.5 w-3.5" /> {eventDateBadge(event.start_at)} · {eventTime(event.start_at)}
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
        </h3>
        <p className="mt-1 flex items-center gap-1.5 font-nunito text-sm text-muted-foreground">
          <MapPin className="h-3.5 w-3.5 shrink-0 text-primary" />
          <span className="truncate">{event.location?.name}</span>
          {distanceKm != null && <span className="shrink-0 text-foreground/70">· {fmtMiles(distanceKm)}</span>}
        </p>
        {event.description && (
          <p className="mt-2 line-clamp-2 font-nunito text-sm text-foreground/80">{event.description}</p>
        )}

        <div className="mt-3 flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 font-nunito text-sm text-muted-foreground">
            <Users className="h-4 w-4" /> {event.interested_count} interested
          </span>
          <span
            role="button"
            tabIndex={0}
            data-testid={`event-interested-${event.id}`}
            onClick={(e) => { e.stopPropagation(); if (!busy) onToggleInterested(event); }}
            onKeyDown={(e) => { if (e.key === "Enter") { e.stopPropagation(); onToggleInterested(event); } }}
            className={`inline-flex items-center gap-1.5 rounded-lg border-2 px-3 py-1.5 font-fredoka text-xs font-bold transition-colors ${
              event.is_interested
                ? "border-primary bg-primary text-primary-foreground"
                : "border-primary/50 bg-primary/10 text-primary hover:bg-primary/20"
            }`}
          >
            <Star className={`h-3.5 w-3.5 ${event.is_interested ? "fill-current" : ""}`} />
            {event.is_interested ? "Interested" : "Interested?"}
          </span>
        </div>
      </div>
    </button>
  );
}
