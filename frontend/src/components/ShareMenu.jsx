import { useState, useRef, useEffect } from "react";
import { Share2, Loader2 } from "lucide-react";
import ShareOptions from "@/components/ShareOptions";

async function tryNativeShare({ url, title, text }) {
  if (!navigator.share) return false;
  try {
    await navigator.share({ title, text, url });
    return true;
  } catch (err) {
    return err?.name === "AbortError"; // dismissed → treat as handled
  }
}

// A generic link-share control: native share sheet on mobile, unified dropdown
// (Copy link + X / Facebook / WhatsApp / Instagram) on desktop. Provide either
// a static `url`/`title`/`text`, or an async `resolve()` that returns them.
export default function ShareMenu({
  resolve,
  url: staticUrl,
  title,
  text,
  label = "Share",
  className = "btn-ghost-cozy flex items-center gap-1.5 px-4 py-2 text-sm",
  iconClassName = "h-4 w-4",
  menuAlign = "right",
  testid = "share-btn",
  menuTestid = "share-menu",
  disabled = false,
  tooltip,
}) {
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  const dataRef = useRef(null);
  const wrapRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  const onClick = async () => {
    if (busy || disabled) return;
    setBusy(true);
    try {
      const data = resolve ? await resolve() : { url: staticUrl, title, text };
      if (!data?.url) return;
      dataRef.current = data;
      const shared = await tryNativeShare(data);
      if (!shared) setOpen(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div ref={wrapRef} className="relative inline-block">
      <button
        data-testid={testid}
        onClick={onClick}
        disabled={busy || disabled}
        title={tooltip}
        className={className}
      >
        {busy ? <Loader2 className={`${iconClassName} animate-spin`} /> : <Share2 className={iconClassName} />} {label}
      </button>
      {open && dataRef.current && (
        <div
          data-testid={menuTestid}
          className={`absolute ${menuAlign === "left" ? "left-0" : "right-0"} z-50 mt-2 w-56 overflow-hidden rounded-xl border-2 border-border bg-card p-1 shadow-xl`}
        >
          <ShareOptions
            url={dataRef.current.url}
            text={dataRef.current.text}
            onAfter={() => setOpen(false)}
          />
        </div>
      )}
    </div>
  );
}
