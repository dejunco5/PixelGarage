import { SiDiscord, SiInstagram, SiReddit, SiBluesky } from "react-icons/si";
import { DISCORD_URL } from "@/lib/discord";

// Single source of truth for the app's social accounts. Add/remove/reorder here;
// only entries with an href render. On mobile, https links open the native app
// automatically when installed.
export const SOCIAL_LINKS = [
  { name: "discord", label: "Join our Discord", href: DISCORD_URL, Icon: SiDiscord },
  { name: "instagram", label: "PixelGarage on Instagram", href: "https://www.instagram.com/pixelgarage_app", Icon: SiInstagram },
  { name: "reddit", label: "PixelGarage on Reddit", href: "https://www.reddit.com/user/pixelgarage_app/", Icon: SiReddit },
  { name: "bluesky", label: "PixelGarage on Bluesky", href: "https://bsky.app/profile/pixelgarage.bsky.social", Icon: SiBluesky },
].filter((s) => s.href);
