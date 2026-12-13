import { ToyBrick, Clapperboard, CarFront } from "lucide-react";

// Toy and Fictional are labels on top of a real vehicle type, not types of their own.
export const KINDS = [
  { id: "real", label: "Real", Icon: CarFront },
  { id: "toy", label: "Toy", Icon: ToyBrick },
  { id: "fictional", label: "Fictional", Icon: Clapperboard },
];

export function kindLabel(item) {
  if (!item) return "";
  if (item.is_toy && item.is_fictional) return "Fictional toy";
  if (item.is_toy) return "Toy";
  if (item.is_fictional) return "Fictional";
  return "";
}

// "Car · Toy · 1967" style subtitle for cards.
export function typeLine(item) {
  return [item?.vehicle_type, kindLabel(item), item?.year].filter(Boolean).join(" · ");
}

// Rarity kind for a record: toys are rated on the toy itself.
export function rarityKind(item) {
  return item?.is_toy ? "toy" : item?.is_fictional ? "fictional" : "";
}

// FilterSortMenu section for Real / Toy / Fictional; hidden until a toy or fictional vehicle exists.
export function kindSections({ value, onChange, counts }) {
  if (!(counts.toy || counts.fictional)) return [];
  return [{
    key: "kind",
    label: "Real, toy or fictional",
    multi: true,
    value,
    onChange,
    defaultId: "all",
    options: [
      { id: "all", label: "All" },
      ...KINDS.filter((k) => (counts[k.id] || 0) > 0).map((k) => ({ ...k, count: counts[k.id] })),
    ],
  }];
}
