// Test/preview builds get a distinct on-theme icon so they're never confused
// with the production app. Detection is hostname-based: the Emergent preview
// runs on *.preview.emergentagent.com (and localhost during local dev); the
// deployed production app runs on its own domain and keeps the normal icon.
const host = typeof window !== "undefined" ? window.location.hostname : "";

export const IS_TEST_BUILD =
  /\.preview\.emergentagent\.com$/.test(host) ||
  host === "localhost" ||
  host === "127.0.0.1";

// In-app header/login/share logo.
export const LOGO_SRC = IS_TEST_BUILD ? "/test-logo-header.png" : "/logo-header.png";

// Swap the browser-tab favicon, PWA install icon and apple-touch icon (and the
// tab title) to the test variants when this is a test build. No-op in production.
export function applyTestBranding() {
  if (!IS_TEST_BUILD || typeof document === "undefined") return;
  const set = (selector, href) => {
    const el = document.querySelector(selector);
    if (el) el.setAttribute("href", href);
  };
  set('link[rel="icon"][sizes="any"]', "/test-favicon.ico");
  set('link[rel="icon"][sizes="32x32"]', "/test-favicon-32.png");
  set('link[rel="icon"][sizes="192x192"]', "/test-icon-192.png");
  set('link[rel="apple-touch-icon"]', "/test-icon-180.png");
  set('link[rel="manifest"]', "/test-manifest.json");
  if (!document.title.startsWith("[TEST]")) {
    document.title = `[TEST] ${document.title}`;
  }
}
