import { forwardRef, useCallback, useEffect, useRef, useState } from "react";

// Theme tokens only: the fade matches the surface the row sits on (card or page background).
const FADE = {
  card: ["bg-gradient-to-r from-card via-card/70 to-transparent", "bg-gradient-to-l from-card via-card/70 to-transparent"],
  background: ["bg-gradient-to-r from-background via-background/70 to-transparent", "bg-gradient-to-l from-background via-background/70 to-transparent"],
};
const RADIUS = { "2xl": ["rounded-l-2xl", "rounded-r-2xl"], xl: ["rounded-l-xl", "rounded-r-xl"], none: ["", ""] };

// Every side-scrolling row: a fade on each edge that has more content past it, updated on scroll and resize.
const ScrollRow = forwardRef(function ScrollRow(
  { wrapClassName = "", className = "", fade = "card", radius = "none", onScroll, testid, children, ...rest }, ref) {
  const el = useRef(null);
  const [edges, setEdges] = useState([false, false]);
  const update = useCallback(() => {
    const n = el.current;
    if (!n) return;
    const l = n.scrollLeft > 4;
    const r = n.scrollWidth - n.clientWidth - n.scrollLeft > 4;
    setEdges((e) => (e[0] === l && e[1] === r ? e : [l, r]));
  }, []);
  const setRef = useCallback((n) => {
    el.current = n;
    if (typeof ref === "function") ref(n);
    else if (ref) ref.current = n;
  }, [ref]);
  useEffect(() => {
    const n = el.current;
    if (!n) return undefined;
    const ro = new ResizeObserver(update);
    const watch = () => { ro.disconnect(); ro.observe(n); [...n.children].forEach((c) => ro.observe(c)); update(); };
    const mo = new MutationObserver(watch);
    mo.observe(n, { childList: true });
    watch();
    return () => { ro.disconnect(); mo.disconnect(); };
  }, [update]);
  const edge = (i, side) => (
    <span aria-hidden data-testid={testid ? `${testid}-fade-${side}` : undefined}
      className={`pointer-events-none absolute inset-y-0 ${side === "left" ? "left-0" : "right-0"} z-10 w-12 transition-opacity duration-200 ${FADE[fade][i]} ${RADIUS[radius][i]} ${edges[i] ? "opacity-100" : "opacity-0"}`} />
  );
  return (
    <div className={`relative ${wrapClassName}`}>
      <div ref={setRef} data-testid={testid} onScroll={(e) => { update(); onScroll?.(e); }} className={className} {...rest}>
        {children}
      </div>
      {edge(0, "left")}
      {edge(1, "right")}
    </div>
  );
});

export default ScrollRow;
