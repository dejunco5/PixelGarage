// The one kicker list (Phase 18, REQ-214): small data-font context line above each section heading.
// Kickers add context (where, when or what kind); they never repeat the heading. Documented in CODE_ATLAS.
export const KICKERS = {
  // Home
  dailies: "Your Dailies",
  seasonal: "Seasonal Events",
  weekly: "This week",
  today: "Resets at midnight",
  spotlight: "This week",
  // Discover
  "rarest-finds": "Collection",
  leaderboards: "Community",
  highlights: "Community",
  trending: "Last 7 days",
  "coming-up": "Events",
  numbers: "All time",
  "hall-of-fame": "All time",
  // Info pages
  manage: "Owner only",
  comments: "Conversation",
  // Profile
  "profile-rarest": "Collection",
  spotlights: "Standings",
  ranks: "Standings",
  // Garage / events
  "happening-now": "Live",
  // Settings
  appearance: "Preferences",
  location: "Preferences",
  units: "Preferences",
  account: "Account",
  privacy: "Account",
  notifications: "Preferences",
  danger: "Account",
  // Admin
  attention: "Admin",
  maintenance: "Admin",
  "two-factor": "Security",
  "ops-events": "System",
  "scan-usage": "System",
  "email-queue": "System",
  "recent-comments": "Moderation",
  // Standalone pages, dialogs, legal
  "share-cta": "Art Garage",
  "how-rarity": "Guide",
  "about-artworks": "Guide",
  "own-key": "Setup",
  report: "Safety",
  "save-route": "Routes",
  "whats-new": "Updates",
  support: "Help",
  legal: "Legal",
  photos: "Event",
  scenes: "Artwork",
  rarest: "Their best",
  comingUp: "On the calendar",
  hallOfFame: "Legends",
  section: "Art Garage",
};

export const kicker = (key) => KICKERS[key] ?? KICKERS.section;
