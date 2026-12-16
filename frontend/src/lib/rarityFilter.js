import { RARITY_LADDER, rarityMeta, rarityIcon } from "@/lib/rarity";


// FilterSortMenu section for rarity (rarest first); empty when nothing is AI-rated.
export function raritySections({ value, onChange, counts }) {
  const tiers = RARITY_LADDER.filter(({ tier }) => (counts[tier] || 0) > 0);
  if (!tiers.length) return [];
  return [{
    key: "rarity",
    label: "Rarity",
    multi: true,
    value,
    onChange,
    defaultId: "all",
    options: [
      { id: "all", label: "All" },
      ...tiers.map(({ tier }) => {
        const meta = rarityMeta(tier);
        return { id: tier, label: meta.label, count: counts[tier], Icon: rarityIcon(tier) };
      }),
    ],
  }];
}
