// The one kicker list (Phase 18, REQ-214): small data-font context line above each section heading.
// Kickers are optional: use one only when it adds real context (where, when, what kind, who sees it). Never repeat
// the heading, the page or the tab, and never say "Owner only" (Phase 18b). Documented in CODE_ATLAS.
export const KICKERS = {
  // Home (Seasonal Events was the pre-Phase-18 eyebrow; "Daily Quests" since Phase 20)
  dailies: "Daily Quests",
  seasonal: "Seasonal Events",
  today: "Resets at Midnight",
  // Discover
  leaderboards: "Who's Ahead",
  highlights: "Best of the Community",
  trending: "On the Rise",
  numbers: "Community Stats",
  hallOfFame: "All-Time Greats",
  comingUp: "On the Calendar",
  // Profiles
  rarest: "Top Three by Rarity",
  passport: "Landmark Stamps",
  spotlights: "Recognition",
  ranks: "Across the Community",
  // Standalone pages, dialogs
  "recent-comments": "Moderation",
  "how-rarity": "Guide",
  "about-artworks": "Guide",
  "own-key": "Setup",
  report: "Safety",
  photos: "Shared by Attendees",
  scenes: "Artwork",
  "share-cta": "Art Garage",
};

export const kicker = (key) => (key ? KICKERS[key] ?? null : null);
