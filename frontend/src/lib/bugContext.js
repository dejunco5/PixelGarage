// Auto-captured client context attached to bug reports so the dev team can
// reproduce issues without asking the user for their setup.
export const APP_VERSION = "0.1.0";

export function collectBugContext() {
  const ctx = {};
  try {
    ctx.app_version = APP_VERSION;
    ctx.user_agent = navigator.userAgent || "";
    ctx.viewport = `${window.innerWidth}x${window.innerHeight}`;
    if (window.screen) ctx.screen = `${window.screen.width}x${window.screen.height}`;
    ctx.language = navigator.language || "";
    const prev = sessionStorage.getItem("pg-prev-path");
    ctx.last_page = prev || window.location.pathname || "";
  } catch {
    // best-effort; never block a bug submission on context capture
  }
  return ctx;
}
