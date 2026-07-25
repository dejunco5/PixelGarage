import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { consumeScrollTop } from "@/lib/scrollIntent";

// Routes that are legitimate deep/public links — never yank these to /home
// on a fresh session (shared routes, public profiles, privacy, login, OAuth).
const DEEP_LINK_PREFIXES = ["/s/", "/gs/", "/u/", "/privacy", "/login", "/verify-email", "/reset-password"];

function isDeepLink(pathname, hash) {
  if (hash?.includes("session_id=")) return true;
  return DEEP_LINK_PREFIXES.some((p) => pathname.startsWith(p));
}

function scrollToTop() {
  window.scrollTo(0, 0);
  if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
  document.documentElement.scrollTop = 0;
  document.body.scrollTop = 0;
}

export default function NavigationManager() {
  const { pathname, hash, key } = useLocation();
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
    if (pathname !== "/home" && !isDeepLink(pathname, hash)) {
      navigate("/home", { replace: true });
    }
  }, [pathname, hash, navigate]);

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
