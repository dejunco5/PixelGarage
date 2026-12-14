import { useEffect } from "react";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';
const DIALOGS = '[role="dialog"][data-state="open"], [role="alertdialog"][data-state="open"]';

// Keyboard focus for a modal layer: moves focus in on open, keeps Tab / Shift+Tab inside,
// and returns focus to whatever opened it on close. Pop-ups stacked on top manage their own focus.
export default function useFocusTrap(ref) {
  useEffect(() => {
    const root = ref.current;
    if (!root) return undefined;
    const opener = document.activeElement;
    if (!root.contains(opener)) root.focus({ preventScroll: true });
    const onKey = (e) => {
      if (e.key !== "Tab") return;
      if ([...document.querySelectorAll(DIALOGS)].some((d) => !root.contains(d))) return;
      const items = [...root.querySelectorAll(FOCUSABLE)].filter((el) => el.getClientRects().length > 0);
      const active = document.activeElement;
      if (!items.length) {
        e.preventDefault();
        root.focus({ preventScroll: true });
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      const inside = root.contains(active) && active !== root;
      if (e.shiftKey && (!inside || active === first)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (!inside || active === last)) {
        e.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      if (opener instanceof HTMLElement && opener.isConnected && opener !== document.body) opener.focus({ preventScroll: true });
    };
  }, [ref]);
}
