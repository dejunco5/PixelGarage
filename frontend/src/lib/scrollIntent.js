// Scroll-to-top intent signal. Only navigations that come from the nav menu
// (top nav, bottom tab bar, logo, user menu, Go Pro) request a scroll to top.
// Every other navigation (spotlight pills, tiles, notifications, deep links,
// back/forward) lets the destination page center its own target or keep the
// current scroll position. NavigationManager consumes this on each navigation.
let _markedAt = 0;
const FRESH_MS = 1500;

export function markScrollTop() {
  _markedAt = Date.now();
}

export function consumeScrollTop() {
  const fresh = _markedAt > 0 && Date.now() - _markedAt < FRESH_MS;
  _markedAt = 0;
  return fresh;
}
