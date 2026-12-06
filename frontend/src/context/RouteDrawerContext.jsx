import { createContext, useContext, useState, useCallback, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Drawer, DrawerContent, DrawerTitle } from "@/components/ui/drawer";
import RouteDetailContent from "@/components/RouteDetailContent";

const RouteDrawerContext = createContext({ openRoute: () => {} });

export const useRouteDrawer = () => useContext(RouteDrawerContext);

const MOBILE_QUERY = "(max-width: 767px)";

function isMobile() {
  return typeof window !== "undefined" && window.matchMedia(MOBILE_QUERY).matches;
}

// Provides openRoute(id, { from }). On narrow/mobile viewports it opens the route
// detail inside a bottom drawer (staying on the current page). On larger viewports
// it navigates to the full /routes/:id page (existing behavior preserved).
export function RouteDrawerProvider({ children }) {
  const navigate = useNavigate();
  const [routeId, setRouteId] = useState(null);
  const [open, setOpen] = useState(false);

  const openRoute = useCallback(
    (id, opts = {}) => {
      if (!id) return;
      if (isMobile()) {
        setRouteId(id);
        setOpen(true);
      } else {
        navigate(`/routes/${id}`, opts.from ? { state: { from: opts.from } } : undefined);
      }
    },
    [navigate]
  );

  const close = useCallback(() => setOpen(false), []);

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
      <Drawer open={open} onOpenChange={setOpen}>
        <DrawerContent
          data-testid="route-drawer"
          className="z-[120] max-h-[92vh] border-2 border-border"
        >
          <DrawerTitle className="sr-only">Route details</DrawerTitle>
          <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-8 pt-2">
            {routeId && (
              <RouteDetailContent
                id={routeId}
                variant="drawer"
                onClose={close}
                onDeleted={close}
              />
            )}
          </div>
        </DrawerContent>
      </Drawer>
    </RouteDrawerContext.Provider>
  );
}
