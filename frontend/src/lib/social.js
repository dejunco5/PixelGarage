import { SiDiscord } from "react-icons/si";
import { DISCORD_URL } from "@/lib/discord";

// Single source of truth for the app's social accounts. Add/remove/reorder here;
// only entries with an href render. On mobile, https links open the native app
// automatically when installed.
export const SOCIAL_LINKS = [
  { name: "discord", label: "Join our Discord", href: DISCORD_URL, Icon: SiDiscord },
].filter((s) => s.href);
