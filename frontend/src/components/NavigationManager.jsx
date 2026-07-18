import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";

// Routes that are legitimate deep/public links — never yank these to /home
// on a fresh session (shared routes, public profiles, privacy, login, OAuth).
const DEEP_LINK_PREFIXES = ["/s/", "/u/", "/privacy", "/login"];

function isDeepLink(pathname, hash) {
  if (hash?.includes("session_id=")) return true;
  return DEEP_LINK_PREFIXES.some((p) => pathname.startsWith(p));
}

export default function NavigationManager() {
  const { pathname, hash, search } = useLocation();
  const navigate = useNavigate();
  const didSessionRedirect = useRef(false);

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

  // 2) Scroll to the very top on every route change. iOS Safari is unreliable
  //    with a single window.scrollTo, and map/async pages can shift layout a few
  //    frames later, so reset every scrollable root and re-assert over the first
  //    ~350ms after the new page paints. EXCEPTION: when the destination carries
  //    an intentional in-page target (?panel= spotlight deep-link), skip it so
  //    CommunityPanel can center that section instead of us yanking to top.
  useEffect(() => {
    const params = new URLSearchParams(search);
    if (params.get("panel") || params.get("focusTile")) return;
    const toTop = () => {
      window.scrollTo(0, 0);
      if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
      document.documentElement.scrollTop = 0;
      document.body.scrollTop = 0;
    };
    toTop();
    const raf = requestAnimationFrame(toTop);
    const timers = [setTimeout(toTop, 80), setTimeout(toTop, 200), setTimeout(toTop, 350)];
    return () => {
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
    };
  }, [pathname, search]);

  return null;
}
