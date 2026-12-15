import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import { Drawer, DrawerContent, DrawerTitle } from "@/components/ui/drawer";
import { useIsMobile } from "@/hooks/useIsMobile";
import useBackClose from "@/hooks/useBackClose";
import useFocusTrap from "@/hooks/useFocusTrap";

// Shared info shell (Phase 10): desktop = centred panel over the page with an X (the vehicle
// overlay's look); phone (≤767px, reacts to resize) = the Vaul pull-up drawer. Back, Escape,
// backdrop and X close it; `skipBackRef.current = true` before closing when the content
// navigates away, so closing doesn't also pop the new page off the history.
// Escape layering: true when a pop-up other than this shell was open as Escape was pressed
// (captured before that pop-up closes itself), so only the top layer closes.
function useOtherLayerAtEscape(selfRef) {
  const other = useRef(false);
  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      const open = [...document.querySelectorAll('[role="dialog"][data-state="open"], [role="alertdialog"][data-state="open"]')];
      other.current = open.some((d) => d !== selfRef.current && !d.contains(selfRef.current));
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [selfRef]);
  return other;
}

function DesktopPanel({ testid, title, onClose, children }) {
  const ref = useRef(null);
  const other = useOtherLayerAtEscape(ref);
  useFocusTrap(ref);
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape" && !other.current) onClose(); };
    window.addEventListener("keydown", onKey);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    ref.current?.focus();
    return () => { window.removeEventListener("keydown", onKey); document.body.style.overflow = prevOverflow; };
  }, [onClose, other]);
  return (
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
    </div>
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

function MobileDrawer({ testid, title, onClose, children }) {
  const ref = useRef(null);
  const other = useOtherLayerAtEscape(ref);
  return (
    <Drawer open onOpenChange={(o) => { if (!o) onClose(); }}>
      <DrawerContent ref={ref} data-testid={testid} className="max-h-[92vh] border-2 border-border"
        onEscapeKeyDown={(e) => { if (other.current) e.preventDefault(); }}>
        <DrawerTitle className="sr-only">{title}</DrawerTitle>
        <div data-testid="info-shell" className="min-h-0 flex-1 overflow-y-auto px-4 pb-[calc(2rem+env(safe-area-inset-bottom))] pt-2">
          {children}
        </div>
      </DrawerContent>
    </Drawer>
  );
}
