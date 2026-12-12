// Single source of truth for the app's social accounts. Add/remove/reorder here;
// only entries with an href render. On mobile, https links open the native app
// automatically when installed.
export const SOCIAL_LINKS = [
  // e.g. { name: "instagram", label: "Follow us on Instagram", href: "https://…", Icon: SiInstagram },
].filter((s) => s.href);
