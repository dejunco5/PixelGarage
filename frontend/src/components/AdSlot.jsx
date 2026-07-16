import { useEffect, useRef } from "react";
import { useAuth } from "@/context/AuthContext";

const CLIENT = process.env.REACT_APP_ADSENSE_CLIENT;

// Loads the AdSense script once (only when a client id is configured).
function ensureScript() {
  if (!CLIENT) return;
  if (document.querySelector("script[data-adsbygoogle]")) return;
  const s = document.createElement("script");
  s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${CLIENT}`;
  s.async = true;
  s.crossOrigin = "anonymous";
  s.setAttribute("data-adsbygoogle", "true");
  document.head.appendChild(s);
}

// Renders a responsive AdSense unit. Hidden for Pro users and when no client id is set.
export default function AdSlot({ slot = "", className = "", label = true, testid = "ad-slot" }) {
  const ref = useRef(null);
  const pushed = useRef(false);
  const { user } = useAuth();
  const isPro = user && user.is_pro;

  useEffect(() => {
    if (!CLIENT || isPro) return;
    ensureScript();
    const ins = ref.current;
    // Push once per <ins>; guards against StrictMode double-invoke / remounts
    // which otherwise trigger an async adsbygoogle TagError.
    if (!ins || pushed.current || ins.getAttribute("data-adsbygoogle-status")) return;
    pushed.current = true;
    try {
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    } catch {
      /* ignore */
    }
  }, [isPro]);

  if (!CLIENT || isPro) return null;

  return (
    <div data-testid={testid} className={`card-cozy overflow-hidden p-2 ${className}`}>
      {label && (
        <p className="mb-1 text-center font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
          advertisement
        </p>
      )}
      <ins
        ref={ref}
        className="adsbygoogle"
        style={{ display: "block", minHeight: 90 }}
        data-ad-client={CLIENT}
        data-ad-slot={slot}
        data-ad-format="auto"
        data-full-width-responsive="true"
      />
    </div>
  );
}
