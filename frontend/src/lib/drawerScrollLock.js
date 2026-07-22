// Jump-free page scroll lock for vaul drawers.
//
// vaul's default scroll lock sets `position: fixed` + a top offset on <body>.
// On iOS Safari that offset is recomputed as the toolbar shows/hides during
// drag/scroll, making the background jump sporadically. We run vaul with
// `noBodyStyles` (no position:fixed) and instead lock scroll here with plain
// `overflow: hidden`, which holds scroll position steady (no jump) on iOS.
//
// A single MutationObserver watches for any OPEN vaul drawer in the DOM and
// toggles the lock accordingly, so it works no matter how/where drawers mount.
let initialized = false;

export function initDrawerScrollLock() {
  if (initialized || typeof document === "undefined") return;
  initialized = true;

  let locked = false;

  const apply = () => {
    const shouldLock = !!document.querySelector('[data-vaul-drawer][data-state="open"]');
    if (shouldLock === locked) return;
    locked = shouldLock;
    const html = document.documentElement;
    const body = document.body;
    if (shouldLock) {
      const scrollbar = window.innerWidth - html.clientWidth;
      html.style.overflow = "hidden";
      body.style.overflow = "hidden";
      if (scrollbar > 0) body.style.paddingRight = `${scrollbar}px`;
    } else {
      html.style.overflow = "";
      body.style.overflow = "";
      body.style.paddingRight = "";
    }
  };

  const observer = new MutationObserver(apply);
  observer.observe(document.body, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["data-state"],
  });
  apply();
}
