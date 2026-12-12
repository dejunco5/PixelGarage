// Rarity tiers use fixed, semantic game colors (like medal colors) that stay
// consistent across all themes. Solid fills + white text keep them legible when
// the badge sits on top of a busy scene/photo background (e.g. gallery cards).
export const RARITY_TIERS = {
  common: {
    label: "Common",
    icon: "Circle",
    cls: "border-white/25 bg-slate-600 text-white",
  },
  uncommon: {
    label: "Uncommon",
    icon: "Gem",
    cls: "border-white/25 bg-emerald-600 text-white",
  },
  rare: {
    label: "Rare",
    icon: "Gem",
    cls: "border-white/25 bg-sky-600 text-white",
  },
  epic: {
    label: "Epic",
    icon: "Sparkles",
    cls: "border-white/25 bg-violet-600 text-white",
    confetti: ["#7c3aed", "#a78bfa", "#5b21b6", "#ffffff"],
  },
  legendary: {
    label: "Legendary",
    icon: "Crown",
    cls: "border-white/30 bg-amber-500 text-white",
    confetti: ["#f59e0b", "#fcd34d", "#b45309", "#ffffff"],
  },
  mythic: {
    label: "Mythic",
    icon: "Flame",
    cls: "border-white/30 bg-rose-600 text-white",
    confetti: ["#e11d48", "#fb7185", "#9f1239", "#ffffff"],
  },
};

export function rarityMeta(tier) {
  return RARITY_TIERS[tier] || RARITY_TIERS.common;
}

// Score ranges + bonus XP per tier, rarest first (mirrors backend rarity.py / leveling.py).
export const RARITY_LADDER = [
  { tier: "mythic", min: 95, max: 100, xp: 75 },
  { tier: "legendary", min: 82, max: 94, xp: 50 },
  { tier: "epic", min: 62, max: 81, xp: 25 },
  { tier: "rare", min: 42, max: 61, xp: 10 },
  { tier: "uncommon", min: 24, max: 41, xp: 0 },
  { tier: "common", min: 0, max: 23, xp: 0 },
];

// Derive the rarity tier from the AI real-world score (mirrors backend rarity.py).
export function tierFromScore(score) {
  const s = Math.max(0, Math.min(100, Number(score) || 0));
  if (s >= 95) return "mythic";
  if (s >= 82) return "legendary";
  if (s >= 62) return "epic";
  if (s >= 42) return "rare";
  if (s >= 24) return "uncommon";
  return "common";
}

// A short, human blurb about why this vehicle has its rarity (the AI's reason).
export function rarityBlurb(rarity) {
  if (!rarity) return "";
  return rarity.reason || rarityMeta(rarity.tier).label;
}
