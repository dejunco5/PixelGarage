import { createContext, useContext, useCallback, useRef, useState } from "react";
import * as AlertDialogPrimitive from "@radix-ui/react-alert-dialog";
import { AlertTriangle } from "lucide-react";

const ConfirmContext = createContext(null);

// App-wide, promise-based confirmation dialog. Call `confirm({...})` from any
// component (via useConfirm) and await the boolean result. Rendered at a very
// high z-index so it sits above full-screen overlays (e.g. the vehicle-info page).
export function ConfirmProvider({ children }) {
  const [state, setState] = useState({ open: false, opts: {} });
  const resolver = useRef(null);

  const confirm = useCallback(
    (opts = {}) =>
      new Promise((resolve) => {
        resolver.current = resolve;
        setState({ open: true, opts });
      }),
    []
  );

  const settle = (result) => {
    setState((s) => ({ ...s, open: false }));
    if (resolver.current) {
      resolver.current(result);
      resolver.current = null;
    }
  };

  const { open, opts } = state;
  const {
    title = "Are you sure?",
    description,
    confirmText = "Confirm",
    cancelText = "Cancel",
    destructive = true,
  } = opts;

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
          <AlertDialogPrimitive.Overlay
            className="fixed inset-0 z-[3000] bg-black/60 backdrop-blur-sm data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0"
          />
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

            <div className="mt-6 flex justify-end gap-2">
              <button
                data-testid="confirm-cancel"
                onClick={() => settle(false)}
                className="rounded-xl border-2 border-b-4 border-border bg-card px-5 py-2.5 font-fredoka font-semibold text-foreground transition-transform duration-150 hover:bg-muted active:translate-y-1 active:border-b-2"
              >
                {cancelText}
              </button>
              <button
                data-testid="confirm-accept"
                onClick={() => settle(true)}
                className={
                  destructive
                    ? "rounded-xl border-2 border-b-4 border-destructive bg-destructive px-5 py-2.5 font-fredoka font-semibold text-destructive-foreground transition-transform duration-150 hover:opacity-90 active:translate-y-1 active:border-b-2"
                    : "btn-primary-cozy px-5 py-2.5"
                }
              >
                {confirmText}
              </button>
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
