import { useEffect } from "react";
import { useAuth } from "@/context/AuthContext";

const CLIENT = process.env.REACT_APP_ADSENSE_CLIENT;

// Global AdSense Auto Ads loader. Injects the AdSense script exactly once for
// eligible non-Pro users (guests included). Pro users stay ad-free. Actual ad
// placement/fill is controlled by the AdSense dashboard (Auto Ads).
export default function AutoAds() {
  const { user } = useAuth();

  // user: null = auth still resolving, false = guest, object = logged in.
  const resolved = user !== null;
  const isPro = !!(user && user.is_pro);
  const eligible = resolved && !isPro;

  useEffect(() => {
    if (!CLIENT || !eligible) return;
    if (document.querySelector("script[data-adsbygoogle]")) return;
    const s = document.createElement("script");
    s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${CLIENT}`;
    s.async = true;
    s.crossOrigin = "anonymous";
    s.setAttribute("data-adsbygoogle", "true");
    document.head.appendChild(s);
  }, [eligible]);

  return null;
}
