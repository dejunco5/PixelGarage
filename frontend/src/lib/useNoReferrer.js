import { useEffect } from "react";

// Applies `Referrer-Policy: no-referrer` while the mounting page is active by
// injecting a <meta name="referrer"> tag (removed on unmount). Used on the
// password-reset / email-verify pages so the single-use token in the URL can
// never leak to third parties (ads, images, analytics) via the Referer header.
export function useNoReferrer() {
  useEffect(() => {
    const meta = document.createElement("meta");
    meta.name = "referrer";
    meta.content = "no-referrer";
    document.head.appendChild(meta);
    return () => {
      if (meta.parentNode) meta.parentNode.removeChild(meta);
    };
  }, []);
}
