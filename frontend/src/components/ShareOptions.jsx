import { Link as LinkIcon, ExternalLink } from "lucide-react";
import { toast } from "sonner";
import { openSocialShare, SOCIAL_NETWORKS, socialLabel } from "@/lib/socialShare";

// A single styled row used by every share menu across the app.
export function ShareMenuItem({ onClick, icon: Icon, children, tid }) {
  return (
    <button
      type="button"
      data-testid={tid}
      onClick={onClick}
      className="tap-surface flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left font-nunito text-body text-foreground transition-colors hover:bg-muted"
    >
      <Icon className="icon-md text-primary" /> {children}
    </button>
  );
}

// The unified list of share destinations: Copy link, any surface-specific
// extra items (e.g. Download Snap / Open preview), then the social options
// (X, Facebook, WhatsApp, Instagram). Reused by the sprite, garage, event and
// route share surfaces so they all look and behave the same.
export default function ShareOptions({ url, text = "", extraItems = null, onAfter }) {
  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(url);
      toast.success("Share link copied to clipboard!");
    } catch {
      toast.info(url);
    }
    onAfter?.();
  };
  const social = (n) => {
    openSocialShare(n, { url, text });
    onAfter?.();
  };
  return (
    <>
      <ShareMenuItem onClick={copyLink} icon={LinkIcon} tid="share-copy-link">
        Copy link
      </ShareMenuItem>
      {extraItems}
      <div className="my-1 border-t border-border" />
      {SOCIAL_NETWORKS.map((n) => (
        <ShareMenuItem key={n} onClick={() => social(n)} icon={ExternalLink} tid={`share-${n}`}>
          {socialLabel(n)}
        </ShareMenuItem>
      ))}
    </>
  );
}
