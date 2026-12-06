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
  },
  legendary: {
    label: "Legendary",
    icon: "Crown",
    cls: "border-white/30 bg-amber-500 text-white",
  },
};

export function rarityMeta(tier) {
  return RARITY_TIERS[tier] || RARITY_TIERS.common;
}

// A short, human blurb about how rare this vehicle is in the community.
export function rarityBlurb(rarity) {
  if (!rarity) return "";
  const c = rarity.count || 1;
  if (c <= 1) return "The only one in the community";
  if (c === 2) return "Only 2 in the community";
  return `${c} in the community`;
}
