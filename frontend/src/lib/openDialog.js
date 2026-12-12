// True while a pop-up (dialog, drawer, confirm) is open, so Escape closes only that pop-up.
// The state is captured when Escape is first pressed, before the pop-up closes itself.
const isOpen = () =>
  Boolean(document.querySelector('[role="dialog"][data-state="open"], [role="alertdialog"][data-state="open"]'));

let openAtEscape = false;
if (typeof window !== "undefined") {
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") openAtEscape = isOpen();
  }, true);
}

export const openDialog = () => openAtEscape || isOpen();
