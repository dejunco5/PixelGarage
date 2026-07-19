import { createContext, useContext, useState, useCallback, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Drawer, DrawerContent, DrawerTitle } from "@/components/ui/drawer";
import EventDetail from "@/components/EventDetail";

const EventDrawerContext = createContext({ openEvent: () => {} });

export const useEventDrawer = () => useContext(EventDrawerContext);

const MOBILE_QUERY = "(max-width: 767px)";

function isMobile() {
  return typeof window !== "undefined" && window.matchMedia(MOBILE_QUERY).matches;
}

// openEvent(id, { from, onChanged }). Narrow viewports open a bottom drawer;
// larger viewports navigate to the full /events/:id page.
export function EventDrawerProvider({ children }) {
  const navigate = useNavigate();
  const [eventId, setEventId] = useState(null);
  const [open, setOpen] = useState(false);
  const [onChangedCb, setOnChangedCb] = useState(null);

  const openEvent = useCallback(
    (id, opts = {}) => {
      if (!id) return;
      if (isMobile()) {
        setEventId(id);
        setOnChangedCb(() => opts.onChanged || null);
        setOpen(true);
      } else {
        navigate(`/events/${id}`, opts.from ? { state: { from: opts.from } } : undefined);
      }
    },
    [navigate]
  );

  const close = useCallback(() => setOpen(false), []);

  useEffect(() => {
    if (open) return;
    const t = setTimeout(() => setEventId(null), 320);
    return () => clearTimeout(t);
  }, [open]);

  return (
    <EventDrawerContext.Provider value={{ openEvent }}>
      {children}
      <Drawer open={open} onOpenChange={setOpen}>
        <DrawerContent
          data-testid="event-drawer"
          className="z-[120] max-h-[92vh] border-2 border-border"
        >
          <DrawerTitle className="sr-only">Event details</DrawerTitle>
          <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-8 pt-2">
            {eventId && (
              <EventDetail
                eventId={eventId}
                onClose={close}
                onChanged={() => onChangedCb?.()}
              />
            )}
          </div>
        </DrawerContent>
      </Drawer>
    </EventDrawerContext.Provider>
  );
}
