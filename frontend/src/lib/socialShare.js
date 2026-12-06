import { toast } from "sonner";

// Social destinations offered on the desktop share menu, in display order.
export const SOCIAL_NETWORKS = ["x", "facebook", "whatsapp", "instagram"];

export function socialLabel(network) {
  return {
    x: "Share on X",
    facebook: "Share on Facebook",
    whatsapp: "Share on WhatsApp",
    instagram: "Share on Instagram",
  }[network];
}

// Open a social share destination. X / Facebook / WhatsApp have web share
// intents; Instagram has NONE (no web URL to post a link), so we copy the link
// and guide the user to paste it in the app.
export function openSocialShare(network, { url, text = "" }) {
  if (network === "instagram") {
    const guide = () =>
      toast.success("Link copied — open Instagram and paste it into your story, bio, or DM.");
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(url).then(guide, () => toast.info(url));
    } else {
      toast.info(url);
    }
    return;
  }
  const u = encodeURIComponent(url);
  const t = encodeURIComponent(text);
  const map = {
    x: `https://twitter.com/intent/tweet?text=${t}&url=${u}`,
    facebook: `https://www.facebook.com/sharer/sharer.php?u=${u}`,
    whatsapp: `https://wa.me/?text=${t}%20${u}`,
  };
  window.open(map[network], "_blank", "noopener,noreferrer");
}
