import { useState, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { Cookie } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

// Reserve page space under the banner (its height + gap to the viewport bottom) so nothing sits beneath it.
function useReservedSpace(ref, active, layoutKey) {
  useEffect(() => {
    const el = ref.current;
    if (!active || !el) return undefined;
    const root = document.documentElement;
    const update = () => {
      const space = Math.max(0, Math.ceil(window.innerHeight - el.getBoundingClientRect().top + 12));
      root.style.setProperty("--consent-space", `${space}px`);
    };
    update();
    document.body.classList.add("consent-open");
    const ro = new ResizeObserver(update);
    ro.observe(el);
    window.addEventListener("resize", update);
    return () => {
      ro.disconnect();
      window.removeEventListener("resize", update);
      document.body.classList.remove("consent-open");
      root.style.removeProperty("--consent-space");
    };
  }, [ref, active, layoutKey]); // layoutKey: the banner moves (tab bar appears) without resizing
}

export default function ConsentBanner() {
  const { user } = useAuth();
  const [visible, setVisible] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    if (!localStorage.getItem("pg-consent")) setVisible(true);
  }, []);


  const accept = () => {
    localStorage.setItem("pg-consent", "accepted");
    setVisible(false);
  };

  // On phones, sit above the bottom tab bar when it's present (signed in) and clear the home indicator.
  const mobileBottom =
    user && !user.is_guest
      ? "bottom-[calc(5rem+env(safe-area-inset-bottom))]"
      : "bottom-[calc(1rem+env(safe-area-inset-bottom))]";
  useReservedSpace(ref, visible, mobileBottom);

  if (!visible) return null;

  return (
    <div
      ref={ref}
      data-testid="consent-banner"
      role="region"
      aria-label="Cookie notice"
      className={`fixed inset-x-3 z-banner mx-auto max-w-3xl ${mobileBottom} md:bottom-6`}
    >
      <div className="card-cozy flex flex-col items-center gap-3 p-4 sm:flex-row sm:justify-between">
        <div className="flex items-start gap-3">
          <Cookie className="mt-0.5 h-5 w-5 flex-shrink-0 text-primary" />
          <p className="font-nunito text-sm text-foreground">
            We only use cookies to keep you signed in and your account secure — no ads or trackers.{" "}
            <Link to="/privacy" className="font-semibold text-primary underline">
              Privacy Policy
            </Link>
            .
          </p>
        </div>
        <button
          data-testid="consent-accept"
          onClick={accept}
          className="btn-primary-cozy shrink-0 px-5 py-2.5 text-sm"
        >
          Got it
        </button>
      </div>
    </div>
  );
}
