import { createContext, useContext, useCallback, useEffect, useRef, useState } from "react";
import * as AlertDialogPrimitive from "@radix-ui/react-alert-dialog";
import { AlertTriangle } from "lucide-react";

const ConfirmContext = createContext(null);

// App-wide, promise-based confirmation dialog. Call `confirm({...})` from any
// component (via useConfirm) and await the boolean result. Rendered at a very
// high z-index so it sits above full-screen overlays (e.g. the vehicle-info page).
// Pass `holdToConfirm: true` (optionally `holdMs`) to require a press-and-hold
// on the confirm button — used for the most destructive action (delete account).
export function ConfirmProvider({ children }) {
  const [state, setState] = useState({ open: false, opts: {} });
  const resolver = useRef(null);

  const [holdProgress, setHoldProgress] = useState(0);
  const holdRAF = useRef(null);
  const holdStart = useRef(0);

  const stopHold = useCallback(() => {
    if (holdRAF.current) cancelAnimationFrame(holdRAF.current);
    holdRAF.current = null;
    setHoldProgress(0);
  }, []);

  const confirm = useCallback(
    (opts = {}) =>
      new Promise((resolve) => {
        resolver.current = resolve;
        setState({ open: true, opts });
      }),
    []
  );

  const settle = useCallback(
    (result) => {
      stopHold();
      setState((s) => ({ ...s, open: false }));
      if (resolver.current) {
        resolver.current(result);
        resolver.current = null;
      }
    },
    [stopHold]
  );

  // Cleanup any in-flight hold animation on unmount.
  useEffect(() => stopHold, [stopHold]);

  // Radix's dismissable-layer tracks the pre-modal <body> pointer-events in a
  // single module-level variable shared by ALL layers (incl. vaul's Radix-based
  // Drawer). When this confirm dialog is opened ON TOP of another modal layer
  // (e.g. the notifications Drawer) and then closes, that shared bookkeeping can
  // leave `body { pointer-events: none }` stuck — making the whole app (header +
  // bottom nav) unclickable until a refresh. Once the dialog has closed, ensure
  // the body is interactive again across the close-animation window.
  useEffect(() => {
    if (state.open || typeof document === "undefined") return undefined;
    const clear = () => {
      if (document.body.style.pointerEvents === "none") {
        document.body.style.pointerEvents = "";
      }
    };
    let raf2 = 0;
    const raf1 = requestAnimationFrame(() => {
      raf2 = requestAnimationFrame(clear);
    });
    const t = setTimeout(clear, 400);
    return () => {
      cancelAnimationFrame(raf1);
      cancelAnimationFrame(raf2);
      clearTimeout(t);
    };
  }, [state.open]);

  const { open, opts } = state;
  const {
    title = "Are you sure?",
    description,
    confirmText = "Confirm",
    cancelText = "Cancel",
    destructive = true,
    holdToConfirm = false,
    holdMs = 5000,
  } = opts;

  const startHold = () => {
    holdStart.current = performance.now();
    const tick = (now) => {
      const p = Math.min((now - holdStart.current) / holdMs, 1);
      setHoldProgress(p);
      if (p >= 1) {
        holdRAF.current = null;
        setHoldProgress(0);
        settle(true);
        return;
      }
      holdRAF.current = requestAnimationFrame(tick);
    };
    holdRAF.current = requestAnimationFrame(tick);
  };

  const holding = holdProgress > 0;
  const destructiveBtn =
    "rounded-xl border-2 border-b-4 border-destructive bg-destructive px-5 py-2.5 font-fredoka font-semibold text-destructive-foreground transition-transform duration-150 hover:opacity-90 active:translate-y-1 active:border-b-2";
  // Hold-to-confirm button keeps a fixed size/position (no press animation) so
  // it visually just fills as the user holds.
  const holdBtn =
    "rounded-xl border-2 border-b-4 border-destructive bg-destructive px-5 py-2.5 font-fredoka font-semibold text-destructive-foreground";

  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      <AlertDialogPrimitive.Root
        open={open}
        onOpenChange={(o) => {
          if (!o) settle(false);
        }}
      >
        <AlertDialogPrimitive.Portal>
          <AlertDialogPrimitive.Overlay className="fixed inset-0 z-[3000] bg-black/60 backdrop-blur-sm data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0" />
          <AlertDialogPrimitive.Content
            data-testid="confirm-dialog"
            className="fixed left-1/2 top-1/2 z-[3001] w-full max-w-sm -translate-x-1/2 -translate-y-1/2 rounded-2xl border-2 border-border bg-card p-6 font-nunito shadow-xl data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0 data-[state=open]:zoom-in-95 data-[state=closed]:zoom-out-95"
          >
            <div className="flex items-start gap-3">
              {destructive && (
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-destructive/15 text-destructive">
                  <AlertTriangle className="h-5 w-5" />
                </span>
              )}
              <div className="min-w-0">
                <AlertDialogPrimitive.Title className="font-fredoka text-xl font-bold text-foreground">
                  {title}
                </AlertDialogPrimitive.Title>
                {description && (
                  <AlertDialogPrimitive.Description className="mt-1 font-nunito text-sm text-muted-foreground">
                    {description}
                  </AlertDialogPrimitive.Description>
                )}
              </div>
            </div>

            {holdToConfirm && (
              <p
                data-testid="confirm-hold-hint"
                className="mt-4 font-vt323 text-[13px] uppercase tracking-wider text-destructive"
              >
                Press &amp; hold the button for {Math.round(holdMs / 1000)} seconds to confirm
              </p>
            )}

            <div className="mt-6 flex justify-end gap-2">
              <button
                data-testid="confirm-cancel"
                onClick={() => settle(false)}
                className="rounded-xl border-2 border-b-4 border-border bg-card px-5 py-2.5 font-fredoka font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
              >
                {cancelText}
              </button>

              {holdToConfirm ? (
                <button
                  data-testid="confirm-accept"
                  onPointerDown={(e) => {
                    e.preventDefault();
                    startHold();
                  }}
                  onPointerUp={stopHold}
                  onPointerLeave={stopHold}
                  onPointerCancel={stopHold}
                  onKeyDown={(e) => {
                    if (e.key !== " " && e.key !== "Enter") return;
                    e.preventDefault();
                    if (!e.repeat && !holdRAF.current) startHold();
                  }}
                  onKeyUp={(e) => {
                    if (e.key === " " || e.key === "Enter") stopHold();
                  }}
                  onBlur={stopHold}
                  aria-label={confirmText}
                  className={`relative select-none overflow-hidden ${holdBtn}`}
                  style={{ touchAction: "none" }}
                >
                  {/* Fill overlay that grows left→right as the user holds. */}
                  <span
                    aria-hidden="true"
                    className="pointer-events-none absolute inset-y-0 left-0 bg-white/35"
                    style={{
                      width: `${holdProgress * 100}%`,
                      transition: holding ? "none" : "width 200ms ease-out",
                    }}
                  />
                  <span className="relative z-10">{confirmText}</span>
                </button>
              ) : (
                <button
                  data-testid="confirm-accept"
                  onClick={() => settle(true)}
                  className={destructive ? destructiveBtn : "btn-primary-cozy px-5 py-2.5"}
                >
                  {confirmText}
                </button>
              )}
            </div>
          </AlertDialogPrimitive.Content>
        </AlertDialogPrimitive.Portal>
      </AlertDialogPrimitive.Root>
    </ConfirmContext.Provider>
  );
}

// Returns confirm(opts) -> Promise<boolean>. Safe no-op fallback if used
// outside the provider (resolves true so behavior never silently breaks).
export function useConfirm() {
  return useContext(ConfirmContext) || (async () => true);
}
