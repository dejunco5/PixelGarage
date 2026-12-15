import { useEffect, useState } from "react";
import { CalendarHeart, Heart, Image as ImageIcon } from "lucide-react";
import api, { mediaUrl } from "@/lib/api";
import { useEventDrawer } from "@/context/EventDrawerContext";
import { useReactionStore, reactionKey } from "@/context/ReactionsContext";
import { eventDateBadge, eventStart, eventTypeIcon } from "@/lib/eventUtils";

// Discover: "Top upcoming events" — up to 5 public events in the next 30 days, most hearts first
// (server-ranked). Same row style as Scenes of the Week; each opens the event info shell.
export default function TopEventsRow() {
  const { openEvent } = useEventDrawer();
  const store = useReactionStore();
  const [events, setEvents] = useState([]);
  useEffect(() => {
    api.get("/events/top").then(({ data }) => setEvents(data.events || [])).catch(() => setEvents([]));
  }, []);
  if (!events.length) return null;
  return (
    <section data-testid="top-events-row" className="mb-6">
      <div className="mb-3 flex items-center gap-2">
        <h2 className="flex items-center gap-2 font-fredoka text-base font-bold text-foreground">
          <CalendarHeart className="h-4 w-4 text-primary" /> Top upcoming events
        </h2>
      </div>
      <div className="-mx-1 flex gap-3 overflow-x-auto px-1 pb-2">
        {events.map((ev) => {
          const hearts = (store?.map[reactionKey("event", ev.id)]?.counts || ev.reactions)?.heart ?? 0;
          const TypeIcon = eventTypeIcon(ev.type);
          return (
            <button
              key={ev.id}
              type="button"
              data-testid={`top-event-${ev.id}`}
              onClick={() => openEvent(ev.id, { from: "/feed" })}
              title={ev.title}
              className="group relative w-40 shrink-0 overflow-hidden rounded-xl border-2 border-border bg-card text-left transition-transform hover:-translate-y-1 hover:border-primary"
            >
              <div className="relative flex aspect-[4/3] w-full items-center justify-center overflow-hidden bg-muted">
                {ev.cover_image ? (
                  <img src={mediaUrl(ev.cover_image)} alt="" loading="lazy" className="h-full w-full object-cover" />
                ) : (
                  <TypeIcon className="h-8 w-8 text-primary/60" />
                )}
                <span data-testid={`top-event-hearts-${ev.id}`} className="absolute right-1.5 top-1.5 flex items-center gap-1 rounded-full bg-card/90 px-2 py-0.5 font-fredoka text-[11px] font-bold text-foreground">
                  <Heart className="h-3 w-3 fill-current text-primary" /> {hearts}
                </span>
              </div>
              <div className="px-2.5 py-2">
                <p className="font-vt323 text-[12px] uppercase tracking-wider text-secondary">{eventDateBadge(eventStart(ev), ev.event_tz)}</p>
                <p className="truncate font-fredoka text-sm font-semibold text-foreground">{ev.title}</p>
                {ev.photo_count > 0 && (
                  <p className="flex items-center gap-1 font-nunito text-[11px] text-muted-foreground"><ImageIcon className="h-3 w-3" /> {ev.photo_count}</p>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
