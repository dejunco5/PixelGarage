import { useEffect, useRef } from "react";
import { useLocation, useNavigate, useNavigationType } from "react-router-dom";
import { consumeScrollTop } from "@/lib/scrollIntent";

// Routes that are legitimate deep/public links — never yank these to /home
// on a fresh session (shared routes, public profiles, privacy, login, OAuth).
const DEEP_LINK_PREFIXES = ["/s/", "/u/", "/privacy", "/login"];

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
  const navType = useNavigationType(); // "POP" | "PUSH" | "REPLACE"
  const navigate = useNavigate();
  const didSessionRedirect = useRef(false);
  // Remembered scroll offset per history entry (by location.key), so back/forward
  // returns to exactly where the user left that page.
  const positions = useRef(new Map());
  // While actively restoring, suppress the scroll listener so intermediate
  // (clamped) offsets don't overwrite the remembered target.
  const restoring = useRef(false);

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

  // 2) Continuously remember the scroll offset of the ACTIVE history entry as the
  //    user scrolls. We deliberately do NOT save on cleanup: passive-effect
  //    cleanup runs after paint, by which point the outgoing page is unmounted
  //    and the browser has clamped scroll to 0 — saving then would wipe the good
  //    value captured live here.
  useEffect(() => {
    const onScroll = () => {
      if (!restoring.current) positions.current.set(key, window.scrollY);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [key]);

  // 3) Position the destination on each navigation:
  //    - POP (back/forward): restore the remembered offset for that entry. The
  //      destination usually remounts + refetches (and lazy/infinite lists grow
  //      over time), so we re-apply on a poll until the target is reachable or a
  //      ~3s budget elapses (best-effort for very long lazy pages).
  //    - Nav-menu PUSH (markScrollTop): scroll to top (re-assert briefly for iOS).
  //    - Any other navigation: leave scroll alone so the destination page can
  //      center its own target (pills, tiles, notifications) or preserve position.
  useEffect(() => {
    if (navType === "POP") {
      const target = positions.current.get(key) ?? 0;
      if (target <= 0) {
        scrollToTop();
        return;
      }
      restoring.current = true;
      let tries = 0;
      let timer = 0;
      const apply = () => {
        window.scrollTo(0, target);
        const reached = Math.abs(window.scrollY - target) <= 2;
        if (!reached && tries++ < 60) {
          timer = setTimeout(apply, 50); // up to ~3s as content loads/grows
        } else {
          restoring.current = false;
          positions.current.set(key, target);
        }
      };
      apply();
      return () => {
        clearTimeout(timer);
        restoring.current = false;
      };
    }
    if (consumeScrollTop()) {
      scrollToTop();
      const raf = requestAnimationFrame(scrollToTop);
      const timers = [setTimeout(scrollToTop, 80), setTimeout(scrollToTop, 200), setTimeout(scrollToTop, 350)];
      return () => {
        cancelAnimationFrame(raf);
        timers.forEach(clearTimeout);
      };
    }
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  return null;
}
