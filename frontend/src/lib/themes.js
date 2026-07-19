// Central registry of all selectable themes. `mode` drives the `.dark` class
// (for background texture + map tiles); `id` maps to a CSS `[data-theme]` block.
export const THEMES = [
  { id: "sunny", label: "Sunny Day", mode: "light", swatch: { bg: "hsl(42 45% 98%)", primary: "hsl(13 68% 63%)", accent: "hsl(37 83% 75%)" } },
  { id: "mint", label: "Mint Breeze", mode: "light", swatch: { bg: "hsl(150 30% 97%)", primary: "hsl(168 55% 40%)", accent: "hsl(95 45% 68%)" } },
  { id: "coastal", label: "Coastal", mode: "light", swatch: { bg: "hsl(205 55% 97%)", primary: "hsl(205 78% 52%)", accent: "hsl(45 90% 68%)" } },
  { id: "blossom", label: "Blossom", mode: "light", swatch: { bg: "hsl(340 50% 98%)", primary: "hsl(332 62% 60%)", accent: "hsl(45 90% 78%)" } },
  { id: "paper", label: "Vintage Paper", mode: "light", swatch: { bg: "hsl(40 38% 94%)", primary: "hsl(24 52% 46%)", accent: "hsl(38 58% 62%)" } },
  { id: "midnight", label: "Night Drive", mode: "dark", swatch: { bg: "hsl(270 16% 12%)", primary: "hsl(27 87% 67%)", accent: "hsl(43 74% 66%)" } },
  { id: "deepsea", label: "Deep Sea", mode: "dark", swatch: { bg: "hsl(215 42% 9%)", primary: "hsl(195 85% 55%)", accent: "hsl(175 70% 48%)" } },
  { id: "terminal", label: "Terminal Green", mode: "dark", swatch: { bg: "hsl(150 22% 8%)", primary: "hsl(140 62% 48%)", accent: "hsl(55 78% 58%)" } },
  { id: "campfire", label: "Campfire", mode: "dark", swatch: { bg: "hsl(20 24% 10%)", primary: "hsl(25 90% 58%)", accent: "hsl(45 85% 60%)" } },
  { id: "crimson", label: "Crimson Dusk", mode: "dark", swatch: { bg: "hsl(260 22% 9%)", primary: "hsl(345 80% 60%)", accent: "hsl(320 70% 64%)" } },
  // ---- Secret Easter-egg themes (hidden until unlocked; not part of Auto light/dark pairing) ----
  { id: "neon", label: "Neon Cruise", mode: "dark", secret: true, swatch: { bg: "hsl(258 45% 8%)", primary: "hsl(322 90% 62%)", accent: "hsl(190 95% 55%)" } },
  { id: "pitlane", label: "Pit Lane", mode: "light", secret: true, swatch: { bg: "hsl(210 20% 96%)", primary: "hsl(22 90% 52%)", accent: "hsl(214 85% 52%)" } },
  { id: "blueprint", label: "Blueprint", mode: "dark", secret: true, swatch: { bg: "hsl(214 60% 12%)", primary: "hsl(196 90% 58%)", accent: "hsl(180 70% 55%)" } },
  { id: "trailblazer", label: "Trailblazer", mode: "light", secret: true, swatch: { bg: "hsl(34 42% 93%)", primary: "hsl(18 62% 48%)", accent: "hsl(95 30% 60%)" } },
  { id: "noir", label: "Arcade Noir", mode: "dark", secret: true, swatch: { bg: "hsl(0 0% 7%)", primary: "hsl(45 90% 58%)", accent: "hsl(0 0% 70%)" } },
  { id: "gameboy", label: "Game Boy DMG", mode: "light", secret: true, swatch: { bg: "hsl(74 38% 72%)", primary: "hsl(120 34% 26%)", accent: "hsl(96 42% 42%)" } },
];

export const SECRET_THEME_IDS = THEMES.filter((t) => t.secret).map((t) => t.id);

export const THEME_IDS = THEMES.map((t) => t.id);
export const THEME_MAP = Object.fromEntries(THEMES.map((t) => [t.id, t]));

// Map legacy stored values ("light"/"dark") to the new default theme ids.
export function normalizeTheme(value) {
  if (value === "light") return "sunny";
  if (value === "dark") return "midnight";
  return THEME_MAP[value] ? value : null;
}

export function themeMode(id) {
  return THEME_MAP[id]?.mode || "light";
}
