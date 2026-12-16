import { Circle, Triangle, Diamond, Star, Crown, Flame } from "lucide-react";

// Rarity tiers use fixed, semantic game colours (like medal colours), the same hue in every theme.
// Pills are OUTLINED (Phase 17): an opaque tint, a coloured border and coloured text, never a filled
// "button" look, so legendary gold can't be mistaken for a primary button (pitlane, noir, carnival).
export const RARITY_TIERS = {
  common: {
    label: "Common",
    cls: "border-slate-500 bg-slate-50 text-slate-800 dark:border-slate-400 dark:bg-slate-950 dark:text-slate-200",
  },
  uncommon: {
    label: "Uncommon",
    cls: "border-emerald-500 bg-emerald-50 text-emerald-800 dark:border-emerald-400 dark:bg-emerald-950 dark:text-emerald-200",
  },
  rare: {
    label: "Rare",
    cls: "border-sky-500 bg-sky-50 text-sky-800 dark:border-sky-400 dark:bg-sky-950 dark:text-sky-200",
  },
  epic: {
    label: "Epic",
    cls: "border-violet-500 bg-violet-50 text-violet-800 dark:border-violet-400 dark:bg-violet-950 dark:text-violet-200",
    confetti: ["#7c3aed", "#a78bfa", "#5b21b6", "#ffffff"],
  },
  legendary: {
    label: "Legendary",
    cls: "border-amber-500 bg-amber-50 text-amber-800 dark:border-amber-400 dark:bg-amber-950 dark:text-amber-200",
    confetti: ["#f59e0b", "#fcd34d", "#b45309", "#ffffff"],
  },
  mythic: {
    label: "Mythic",
    cls: "border-rose-500 bg-rose-50 text-rose-800 dark:border-rose-400 dark:bg-rose-950 dark:text-rose-200",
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

// One distinct icon per rarity level (Phase 16 icon dictionary); rarity pills show only this icon.
const RARITY_ICONS = { common: Circle, uncommon: Triangle, rare: Diamond, epic: Star, legendary: Crown, mythic: Flame };
export const rarityIcon = (tier) => RARITY_ICONS[tier] || Circle;
