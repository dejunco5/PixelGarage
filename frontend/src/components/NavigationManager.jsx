import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { consumeScrollTop } from "@/lib/scrollIntent";

// Routes that are legitimate deep/public links — never yank these to /home
// on a fresh session (shared routes, public profiles, privacy, login).
const DEEP_LINK_PREFIXES = ["/s/", "/gs/", "/u/", "/privacy", "/terms", "/support", "/login", "/verify-email", "/confirm-email-change", "/reset-password"];

// Path routes with a real target id (e.g. /routes/abc — but not /routes/new)
// are always genuine deep links, matching notify_reaction/notify_trending_route
// links in backend/services/notifications.py.
const DEEP_LINK_ID_ROUTES = [/^\/routes\/(?!new(?:$|\?|\/))[^/?#]+/, /^\/events\/[^/?#]+/];

// Query params that only ever appear on links built to point at a specific
// piece of content (see backend/services/notifications.py and the various
// navigate(`/feed?focusTile=...`) / `?focus=...` / `?panel=...` call sites).
// A bare "/feed" or "/garage" still gates through Home, but one of these
// carrying real state should not be dropped.
const DEEP_LINK_PARAMS = ["badge", "focusTile", "focusScene", "focus", "panel", "token"];

function isDeepLink(pathname, search) {
  if (DEEP_LINK_PREFIXES.some((p) => pathname.startsWith(p))) return true;
  if (DEEP_LINK_ID_ROUTES.some((re) => re.test(pathname))) return true;
  if (search) {
    const params = new URLSearchParams(search);
    if (DEEP_LINK_PARAMS.some((p) => params.has(p))) return true;
  }
  return false;
}

function scrollToTop() {
  window.scrollTo(0, 0);
  if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
  document.documentElement.scrollTop = 0;
  document.body.scrollTop = 0;
}

export default function NavigationManager() {
  const { pathname, search, key } = useLocation();
  const navigate = useNavigate();
  const didSessionRedirect = useRef(false);
  const prevPath = useRef(pathname);

  // Track the path the user is leaving, so a bug report can auto-capture the
  // page they were on before navigating to Support.
  useEffect(() => {
    if (prevPath.current !== pathname) {
      try {
        sessionStorage.setItem("pg-prev-path", prevPath.current);
      } catch {
        // ignore storage failures
      }
      prevPath.current = pathname;
    }
  }, [pathname]);

  // 1) On a brand-new browser session (cold app open / PWA relaunch), always
  //    land on Home — unless the entry point is a genuine deep link.
  useEffect(() => {
    if (didSessionRedirect.current) return;
    didSessionRedirect.current = true;
    if (sessionStorage.getItem("pg-session-started")) return;
    sessionStorage.setItem("pg-session-started", "1");
    if (pathname !== "/home" && !isDeepLink(pathname, search)) {
      navigate("/home", { replace: true });
    }
  }, [pathname, search, navigate]);

  // 2) Scroll to top ONLY when the navigation came from the nav menu or another
  //    "go to a fresh page" action (they call markScrollTop() on click). Every
  //    other navigation — spotlight pills, tiles, notifications, deep links,
  //    back/forward — is left alone so the destination page can center its own
  //    target or keep the current scroll position. Keyed on location.key so it
  //    also fires on same-path nav clicks. iOS Safari is unreliable with a
  //    single scrollTo, so we re-assert over the first ~350ms.
  useEffect(() => {
    if (!consumeScrollTop()) return;
    scrollToTop();
    const raf = requestAnimationFrame(scrollToTop);
    const timers = [setTimeout(scrollToTop, 80), setTimeout(scrollToTop, 200), setTimeout(scrollToTop, 350)];
    return () => {
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
    };
  }, [key]);

  return null;
}
