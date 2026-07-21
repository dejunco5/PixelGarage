// Rarity tiers use fixed, semantic game colors (like medal colors) that stay
// consistent across all themes.
export const RARITY_TIERS = {
  common: {
    label: "Common",
    icon: "Circle",
    cls: "border-slate-400/40 bg-slate-400/15 text-slate-500 dark:text-slate-300",
  },
  uncommon: {
    label: "Uncommon",
    icon: "Gem",
    cls: "border-emerald-500/40 bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
  },
  rare: {
    label: "Rare",
    icon: "Gem",
    cls: "border-sky-500/40 bg-sky-500/15 text-sky-600 dark:text-sky-400",
  },
  epic: {
    label: "Epic",
    icon: "Sparkles",
    cls: "border-violet-500/40 bg-violet-500/15 text-violet-600 dark:text-violet-400",
  },
  legendary: {
    label: "Legendary",
    icon: "Crown",
    cls: "border-amber-500/50 bg-amber-500/15 text-amber-600 dark:text-amber-400",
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
