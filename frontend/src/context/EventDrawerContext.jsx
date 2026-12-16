import { createContext, useContext, useState, useCallback, useEffect, useRef } from "react";
import { ArrowLeft } from "lucide-react";
import InfoShell from "@/components/InfoShell";
import EventDetail from "@/components/EventDetail";

const EventDrawerContext = createContext({ openEvent: () => {} });

export const useEventDrawer = () => useContext(EventDrawerContext);

// openEvent(id, { from, onChanged, backLabel }): opens the event in the shared InfoShell over
// the current page (centred panel on desktop, pull-up drawer on phones).
export function EventDrawerProvider({ children }) {
  const [eventId, setEventId] = useState(null);
  const [open, setOpen] = useState(false);
  const [onChangedCb, setOnChangedCb] = useState(null);
  const [backLabel, setBackLabel] = useState(null);
  const skipBackRef = useRef(false);

  const openEvent = useCallback((id, opts = {}) => {
    if (!id) return;
    setEventId(id);
    setOnChangedCb(() => opts.onChanged || null);
    setBackLabel(opts.backLabel || null);
    setOpen(true);
  }, []);

  const close = useCallback(() => setOpen(false), []);
  // Content calls this right before it navigates elsewhere.
  const closeForNav = useCallback(() => { skipBackRef.current = true; setOpen(false); }, []);

  useEffect(() => {
    if (open) return;
    const t = setTimeout(() => setEventId(null), 320);
    return () => clearTimeout(t);
  }, [open]);

  return (
    <EventDrawerContext.Provider value={{ openEvent }}>
      {children}
      <InfoShell open={open} onClose={close} title="Event details" testid="event-drawer" skipBackRef={skipBackRef}>
        {backLabel && (
          <button type="button" data-testid="info-shell-back" onClick={close}
            className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-body font-semibold text-muted-foreground hover:text-foreground">
            <ArrowLeft className="icon-md" /> {backLabel}
          </button>
        )}
        {eventId && (
              <EventDetail
                key={eventId}
                eventId={eventId}
                onClose={closeForNav}
                onChanged={() => onChangedCb?.()}
              />
        )}
      </InfoShell>
    </EventDrawerContext.Provider>
  );
}
