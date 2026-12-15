import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";
import { Drawer, DrawerContent, DrawerTitle } from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";
import useBackClose from "@/hooks/useBackClose";
import useFocusTrap from "@/hooks/useFocusTrap";
import { dialogAbove } from "@/lib/openDialog";

// Shared info shell (Phase 10): desktop = centred panel over the page with an X (the vehicle
// overlay's look); phone (≤767px, reacts to resize) = the Vaul pull-up drawer. Back, Escape,
// backdrop and X close it; `skipBackRef.current = true` before closing when the content
// navigates away, so closing doesn't also pop the new page off the history.
// Escape closes only the top layer (lib/openDialog `dialogAbove`).

// Body scroll lock that restores whatever was set before (shells can stack).
function useScrollLock() {
  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, []);
}

function DesktopPanel({ testid, title, onClose, children }) {
  const ref = useRef(null);
  useFocusTrap(ref);
  useScrollLock();
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape" && !dialogAbove(ref.current)) onClose(); };
    window.addEventListener("keydown", onKey);
    ref.current?.focus();
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  // Portaled so page order matches open order (dialogAbove relies on it when shells stack).
  return createPortal(
    <div
      ref={ref}
      data-testid={testid}
      role="dialog"
      data-state="open"
      aria-modal="true"
      aria-label={title}
      tabIndex={-1}
      className="fixed inset-0 z-[2050] overflow-y-auto overscroll-contain bg-background/95 backdrop-blur-sm animate-in fade-in duration-200"
    >
      <button
        type="button"
        data-testid="info-shell-close"
        onClick={onClose}
        title="Close"
        aria-label="Close"
        className="fixed right-4 top-4 z-[2150] flex h-11 w-11 items-center justify-center rounded-full border-2 border-b-4 border-border bg-card text-foreground transition-transform duration-150 hover:-translate-y-0.5 active:translate-y-0.5"
      >
        <X className="h-5 w-5" />
      </button>
      <button type="button" tabIndex={-1} aria-hidden="true" data-testid="info-shell-backdrop" onClick={onClose}
        className="fixed inset-0 cursor-default" />
      <div data-testid="info-shell" className="relative mx-auto max-w-3xl px-5 pb-10 pt-10 sm:px-8">{children}</div>
    </div>,
    document.body
  );
}

export default function InfoShell({ open, onClose, title, testid, skipBackRef, children }) {
  const mobile = useIsMobile();
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useBackClose(open, () => closeRef.current(), skipBackRef);
  // When content navigates away, leave history alone (see note above).
  useEffect(() => {
    if (open || !skipBackRef?.current) return;
    skipBackRef.current = false;
  }, [open, skipBackRef]);

  if (!open) return null;
  return mobile ? <MobileDrawer testid={testid} title={title} onClose={onClose}>{children}</MobileDrawer>
    : <DesktopPanel testid={testid} title={title} onClose={onClose}>{children}</DesktopPanel>;
}

// Phone pull-up drawer shared by vehicle, route and event info. Non-modal Vaul + our own
// backdrop, scroll lock and focus trap, so pop-ups portaled outside it (Report, render screen)
// keep keyboard focus. Back handling is the caller's (InfoShell or the vehicle overlay).
export function MobileDrawer({ testid, title, onClose, backdropTestid = "info-shell-backdrop", handleTestid, children }) {
  const [el, setEl] = useState(null);
  const trapRef = useMemo(() => ({ current: el }), [el]);
  useFocusTrap(trapRef);
  useScrollLock();
  return (
    <>
      {createPortal(
        <button type="button" tabIndex={-1} aria-hidden="true" data-testid={backdropTestid} onClick={onClose}
          className="fixed inset-0 z-[2600] cursor-default bg-black/70 animate-in fade-in duration-200" />,
        document.body
      )}
      <Drawer open modal={false} onOpenChange={(o) => { if (!o) onClose(); }}>
        <DrawerContent ref={setEl} data-testid={testid} data-no-ptr handleTestid={handleTestid} aria-describedby={undefined}
          className="max-h-[92vh] border-2 border-border"
          onEscapeKeyDown={(e) => { if (dialogAbove(el)) e.preventDefault(); }}>
          <DrawerTitle className="sr-only">{title}</DrawerTitle>
          <div data-testid="info-shell" className="min-h-0 flex-1 overflow-y-auto px-4 pb-[calc(2rem+env(safe-area-inset-bottom))] pt-2">
            {children}
          </div>
        </DrawerContent>
      </Drawer>
    </>
  );
}
