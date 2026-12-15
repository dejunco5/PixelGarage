// True while a pop-up (dialog, drawer, confirm) is open, so Escape closes only that pop-up.
// The state is captured when Escape is first pressed, before the pop-up closes itself.
export const DIALOGS = '[role="dialog"][data-state="open"], [role="alertdialog"][data-state="open"]';
const openList = () => [...document.querySelectorAll(DIALOGS)];

let atEscape = [];
if (typeof window !== "undefined") {
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") atEscape = openList();
  }, true);
}

export const openDialog = () => atEscape.length > 0 || openList().length > 0;

// True when `d` sits above layer `el`: opened later (later in the page) or inside it.
export const isAbove = (d, el) =>
  d !== el && !d.contains(el) && Boolean(el.compareDocumentPosition(d) & Node.DOCUMENT_POSITION_FOLLOWING);

// For a layer's own Escape handler: was a pop-up above `el` open when Escape was pressed?
export const dialogAbove = (el) => Boolean(el) && atEscape.some((d) => isAbove(d, el));
