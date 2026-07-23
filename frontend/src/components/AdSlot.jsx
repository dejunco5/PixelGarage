import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Crown } from "lucide-react";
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
export default function AdSlot({ slot = "", className = "", label = true, nudge = false, slim = false, testid = "ad-slot" }) {
  const wrapRef = useRef(null);
  const insRef = useRef(null);
  const pushed = useRef(false);
  const [visible, setVisible] = useState(false);
  const { user } = useAuth();
  const isPro = user && user.is_pro;

  // Only mount the <ins> once the wrapper actually has a width. Rendering /
  // pushing an AdSense unit while it sits inside a hidden tab (width 0) throws
  // "No slot size for availableWidth=0", so we wait until it becomes visible.
  useEffect(() => {
    if (!CLIENT || isPro) return;
    const wrap = wrapRef.current;
    if (!wrap) return;
    const check = () => {
      if (wrap.offsetWidth > 0) {
        setVisible(true);
        return true;
      }
      return false;
    };
    if (check()) return;
    const ro = new ResizeObserver(() => {
      // Defer out of the observer callback to avoid "ResizeObserver loop" errors.
      window.requestAnimationFrame(() => {
        if (check()) ro.disconnect();
      });
    });
    ro.observe(wrap);
    return () => ro.disconnect();
  }, [isPro]);

  useEffect(() => {
    if (!visible || pushed.current) return;
    ensureScript();
    const ins = insRef.current;
    if (!ins || ins.getAttribute("data-adsbygoogle-status")) return;
    pushed.current = true;
    try {
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    } catch {
      /* ignore */
    }
  }, [visible]);

  if (!CLIENT || isPro) return null;

  return (
    <div ref={wrapRef} data-testid={testid} className={`card-cozy overflow-hidden ${slim ? "p-1" : "p-2"} ${className}`}>
      <div className={`flex items-center justify-between gap-2 px-1 ${slim ? "mb-0.5" : "mb-1"}`}>
        {label ? (
          <p className="font-vt323 text-xs uppercase tracking-widest text-muted-foreground">
            advertisement
          </p>
        ) : (
          <span />
        )}
        {nudge && (
          <Link
            to="/pro"
            data-testid={`${testid}-go-pro`}
            className="flex shrink-0 items-center gap-1 rounded-full border-2 border-primary/40 bg-primary/10 px-2.5 py-0.5 font-fredoka text-[11px] font-semibold text-primary transition-transform hover:-translate-y-0.5 hover:bg-primary/20"
          >
            <Crown className="h-3 w-3" /> Remove ads — Go Pro
          </Link>
        )}
      </div>
      {visible && (
        <ins
          ref={insRef}
          className="adsbygoogle"
          style={slim ? { display: "block", height: 50, width: "100%" } : { display: "block", minHeight: 90, maxHeight: 280 }}
          data-ad-client={CLIENT}
          data-ad-slot={slot}
          data-ad-format={slim ? "horizontal" : "auto"}
          data-full-width-responsive={slim ? "false" : "true"}
        />
      )}
    </div>
  );
}
