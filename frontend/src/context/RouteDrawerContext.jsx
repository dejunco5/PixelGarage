import { createContext, useContext, useState, useCallback, useEffect, useRef } from "react";
import { ArrowLeft } from "lucide-react";
import InfoShell from "@/components/InfoShell";
import { useIsMobile } from "@/hooks/useIsMobile";
import RouteDetailContent from "@/components/RouteDetailContent";

const RouteDrawerContext = createContext({ openRoute: () => {} });

export const useRouteDrawer = () => useContext(RouteDrawerContext);

// Provides openRoute(id, { from, backLabel }): opens the route in the shared InfoShell over the
// current page (centred panel on desktop, pull-up drawer on phones).
export function RouteDrawerProvider({ children }) {
  const [routeId, setRouteId] = useState(null);
  const [open, setOpen] = useState(false);
  const [backLabel, setBackLabel] = useState(null);
  const [direct, setDirect] = useState(false);
  const skipBackRef = useRef(false);
  const mobile = useIsMobile();

  const openRoute = useCallback((id, opts = {}) => {
    if (!id) return;
    setRouteId(id);
    setBackLabel(opts.backLabel || null);
    setDirect(!!opts.direct);
    setOpen(true);
  }, []);

  const close = useCallback(() => setOpen(false), []);
  // Content calls this right before it navigates elsewhere.
  const closeForNav = useCallback(() => { skipBackRef.current = true; setOpen(false); }, []);

  // Clear the mounted content shortly after the drawer closes so the next open
  // starts fresh (and we don't keep a stale map mounted).
  useEffect(() => {
    if (open) return;
    const t = setTimeout(() => setRouteId(null), 320);
    return () => clearTimeout(t);
  }, [open]);

  return (
    <RouteDrawerContext.Provider value={{ openRoute }}>
      {children}
      <InfoShell open={open} onClose={close} title="Route details" testid="route-drawer" skipBackRef={skipBackRef}>
        {backLabel && (
          <button type="button" data-testid="info-shell-back" onClick={close}
            className="mb-4 inline-flex items-center gap-1.5 font-fredoka text-body font-semibold text-muted-foreground hover:text-foreground">
            <ArrowLeft className="icon-md" /> {backLabel}
          </button>
        )}
        {routeId && (
              <div data-testid={direct && mobile ? "route-detail-page" : undefined}>
                <RouteDetailContent
                  key={routeId}
                  id={routeId}
                  variant={mobile ? "drawer" : "page"}
                  onClose={closeForNav}
                  onDeleted={close}
                />
              </div>
        )}
      </InfoShell>
    </RouteDrawerContext.Provider>
  );
}
