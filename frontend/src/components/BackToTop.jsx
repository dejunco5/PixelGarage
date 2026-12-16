import { useState, useEffect } from "react";
import { ArrowUp } from "lucide-react";

// Floating "back to top" button. Appears once the user scrolls past ~1.5
// viewports on long pages, then gently fades out as it nears the footer at the
// bottom of the page. Pure in-page scroll — does NOT navigate.
export default function BackToTop() {
  const [opacity, setOpacity] = useState(0);

  useEffect(() => {
    const FADE_START = 220; // px from page bottom where the fade begins
    const FADE_END = 48; // px from page bottom where it's fully gone
    const onScroll = () => {
      const y = window.scrollY;
      const vh = window.innerHeight;
      const past = y > vh * 1.5;
      const remaining = document.documentElement.scrollHeight - (y + vh);
      let ramp = 1;
      if (remaining < FADE_START) {
        ramp = Math.min(1, Math.max(0, (remaining - FADE_END) / (FADE_START - FADE_END)));
      }
      setOpacity(past ? ramp : 0);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  const hidden = opacity < 0.05;
  return (
    <button
      type="button"
      data-testid="back-to-top-btn"
      aria-label="Back to top"
      onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
      style={{ opacity }}
      className={`btn-ghost-cozy btn-icon lift-above-consent fixed bottom-32 right-4 z-40 text-primary shadow-lg transition-opacity duration-300 md:bottom-6 md:right-6 ${
        hidden ? "pointer-events-none translate-y-3" : "translate-y-0"
      }`}
    >
      <ArrowUp className="icon-md" />
    </button>
  );
}
