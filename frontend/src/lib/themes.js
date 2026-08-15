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
  { id: "pitlane", label: "Pit Lane", mode: "light", secret: true, swatch: { bg: "hsl(220 10% 93%)", primary: "hsl(48 96% 47%)", accent: "hsl(355 76% 46%)" } },
  { id: "blueprint", label: "Blueprint", mode: "dark", secret: true, swatch: { bg: "hsl(214 60% 12%)", primary: "hsl(196 90% 58%)", accent: "hsl(180 70% 55%)" } },
  { id: "trailblazer", label: "Trailblazer", mode: "light", secret: true, swatch: { bg: "hsl(34 42% 93%)", primary: "hsl(18 62% 48%)", accent: "hsl(95 30% 60%)" } },
  { id: "noir", label: "Getaway Car", mode: "dark", secret: true, swatch: { bg: "hsl(0 0% 7%)", primary: "hsl(45 90% 58%)", accent: "hsl(0 0% 70%)" } },
  { id: "gameboy", label: "Retro Ride", mode: "light", secret: true, swatch: { bg: "hsl(74 38% 72%)", primary: "hsl(120 34% 26%)", accent: "hsl(96 42% 42%)" } },
  { id: "jgarage", label: "Cozy Garage", mode: "dark", secret: true, swatch: { bg: "hsl(28 22% 12%)", primary: "hsl(32 92% 60%)", accent: "hsl(182 58% 52%)" } },
  { id: "toybox", label: "Toy Box", mode: "light", secret: true, swatch: { bg: "hsl(35 40% 95%)", primary: "hsl(8 82% 54%)", accent: "hsl(210 80% 52%)" } },
  // ---- Seasonal holiday themes (auto-applied during their window; hidden otherwise) ----
  { id: "lunar", label: "Lunar New Year", mode: "dark", season: true, swatch: { bg: "hsl(0 40% 10%)", primary: "hsl(0 78% 55%)", accent: "hsl(45 90% 58%)" } },
  { id: "diwali", label: "Diwali", mode: "dark", season: true, swatch: { bg: "hsl(280 30% 10%)", primary: "hsl(32 95% 55%)", accent: "hsl(300 60% 62%)" } },
  { id: "muertos", label: "Día de los Muertos", mode: "dark", season: true, swatch: { bg: "hsl(250 30% 10%)", primary: "hsl(28 92% 56%)", accent: "hsl(315 70% 60%)" } },
  { id: "christmas", label: "Christmas", mode: "dark", season: true, swatch: { bg: "hsl(160 30% 9%)", primary: "hsl(354 70% 52%)", accent: "hsl(140 45% 45%)" } },
  { id: "eid", label: "Eid al-Fitr", mode: "dark", season: true, swatch: { bg: "hsl(160 40% 8%)", primary: "hsl(158 60% 42%)", accent: "hsl(45 85% 60%)" } },
  { id: "hanami", label: "Cherry Blossom", mode: "light", season: true, swatch: { bg: "hsl(340 50% 98%)", primary: "hsl(335 65% 62%)", accent: "hsl(120 30% 62%)" } },
  { id: "aprilfools", label: "April Fools'", mode: "light", season: true, swatch: { bg: "hsl(50 80% 97%)", primary: "hsl(320 85% 60%)", accent: "hsl(190 90% 50%)" } },
  { id: "carnival", label: "Rio Carnival", mode: "dark", season: true, swatch: { bg: "hsl(280 40% 9%)", primary: "hsl(48 95% 55%)", accent: "hsl(150 65% 45%)" } },
  { id: "oktoberfest", label: "Oktoberfest", mode: "light", season: true, swatch: { bg: "hsl(205 45% 97%)", primary: "hsl(210 75% 48%)", accent: "hsl(40 85% 60%)" } },
  { id: "kwanzaa", label: "Kwanzaa", mode: "dark", season: true, swatch: { bg: "hsl(0 0% 8%)", primary: "hsl(0 72% 52%)", accent: "hsl(140 55% 45%)" } },
  { id: "halloween", label: "Halloween", mode: "dark", season: true, swatch: { bg: "hsl(270 30% 8%)", primary: "hsl(25 92% 55%)", accent: "hsl(280 60% 60%)" } },
  { id: "holi", label: "Holi", mode: "light", season: true, swatch: { bg: "hsl(48 60% 98%)", primary: "hsl(320 80% 58%)", accent: "hsl(180 70% 44%)" } },
  { id: "midautumn", label: "Mid-Autumn", mode: "dark", season: true, swatch: { bg: "hsl(230 35% 10%)", primary: "hsl(38 90% 60%)", accent: "hsl(20 80% 55%)" } },
  { id: "midsummer", label: "Midsummer", mode: "light", season: true, swatch: { bg: "hsl(90 40% 97%)", primary: "hsl(90 50% 38%)", accent: "hsl(48 90% 58%)" } },
  { id: "nye", label: "New Year's Eve", mode: "dark", season: true, swatch: { bg: "hsl(240 40% 8%)", primary: "hsl(45 90% 60%)", accent: "hsl(280 70% 62%)" } },
  { id: "stpatricks", label: "St. Patrick's Day", mode: "light", season: true, swatch: { bg: "hsl(120 30% 97%)", primary: "hsl(140 60% 34%)", accent: "hsl(45 85% 55%)" } },
];

export const SEASON_THEME_IDS = THEMES.filter((t) => t.season).map((t) => t.id);

// Background particle effect per seasonal theme (drives <HolidayEffects/>).
export const HOLIDAY_EFFECT = {
  lunar: "confetti", diwali: "embers", muertos: "petals", christmas: "snow",
  eid: "stars", hanami: "petals", carnival: "confetti", oktoberfest: "none",
  kwanzaa: "embers", halloween: "bats", holi: "confetti", midautumn: "lanterns",
  midsummer: "petals", nye: "confetti", stpatricks: "clovers", aprilfools: "confetti",
};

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
