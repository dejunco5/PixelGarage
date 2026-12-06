import { useState, useEffect } from "react";
import { ArrowUp } from "lucide-react";

// Floating "back to top" button. Appears once the user scrolls past ~1.5
// viewports on long pages (feed/discover/garage/routes). Pure in-page scroll —
// does NOT navigate, so it never triggers the nav-menu scroll-to-top logic.
export default function BackToTop() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const onScroll = () => setVisible(window.scrollY > window.innerHeight * 1.5);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <button
      type="button"
      data-testid="back-to-top-btn"
      aria-label="Back to top"
      onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
      className={`fixed right-4 z-40 flex h-12 w-12 items-center justify-center rounded-full border-2 border-border bg-card/95 text-primary shadow-lg backdrop-blur-md transition-all duration-300 hover:-translate-y-1 hover:border-primary hover:text-primary active:scale-95 md:right-6 bottom-32 md:bottom-6 ${
        visible ? "translate-y-0 opacity-100" : "pointer-events-none translate-y-3 opacity-0"
      }`}
    >
      <ArrowUp className="h-5 w-5" strokeWidth={2.5} />
    </button>
  );
}
