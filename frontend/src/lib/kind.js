import { ToyBrick, Clapperboard, CarFront, Globe, Lock } from "lucide-react";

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

const clean = (v) => {
  const s = v == null ? "" : String(v).trim();
  return s && !["unknown", "n/a", "na", "none", "null"].includes(s.toLowerCase()) ? s : "";
};

// "2nd generation (1996–2002)"; an existing "(Phase II)" becomes "(Phase II, 1996–2002)". No range → name only.
function generationWithRange(gen, range) {
  const r = range.replace(/\s*[-–]\s*/, "–");
  if (!gen || !r) return gen;
  return gen.endsWith(")") ? `${gen.slice(0, -1)}, ${r})` : `${gen} (${r})`;
}

// Vehicle details line on cards + info page: type · year · generation (range) · trim · colour (missing parts skipped).
export function vehicleDetailParts(item, { generation, yearRange, color } = {}) {
  return [
    ["type", clean(item?.vehicle_type)],
    ["year", clean(item?.year)],
    ["generation", generationWithRange(clean(generation ?? item?.generation), clean(yearRange ?? item?.year_range))],
    ["trim", clean(item?.trim)],
    ["color", clean(color ?? item?.color)],
  ].filter(([, v]) => v);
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

// Garage-only Public / Private filter; hidden until at least one vehicle is Private.
export function visibilitySections({ value, onChange, counts }) {
  if (!counts.private) return [];
  return [{
    key: "vis",
    label: "Who can see it",
    multi: true,
    value,
    onChange,
    defaultId: "all",
    options: [
      { id: "all", label: "All" },
      { id: "public", label: "Public", Icon: Globe, count: counts.public || 0 },
      { id: "private", label: "Private", Icon: Lock, count: counts.private },
    ],
  }];
}
