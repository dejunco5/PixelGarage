// "Traits" — quick character tags a driver can add to a spotted vehicle.
// (Complements Routes' "Vibes".) Selections are tailored per vehicle type;
// ids/labels are shared across types so a stored id always resolves to a label.

const LABELS = {
  pristine: "Pristine",
  modified: "Modified",
  classic: "Classic",
  vintage: "Vintage",
  slammed: "Slammed",
  "track-ready": "Track-Ready",
  "daily-driver": "Daily Driver",
  "barn-find": "Barn Find",
  luxury: "Luxury",
  "rare-spec": "Rare Spec",
  weathered: "Weathered",
  custom: "Custom",
  "cafe-racer": "Café Racer",
  cruiser: "Cruiser",
  adventure: "Adventure",
  chopper: "Chopper",
  "daily-rider": "Daily Rider",
  lifted: "Lifted",
  "work-worn": "Work-Worn",
  offroad: "Off-Road",
  hauling: "Hauling",
  "heavy-duty": "Heavy-Duty",
  camper: "Camper-Converted",
  "work-van": "Work Van",
  cargo: "Cargo",
  "adventure-ready": "Adventure-Ready",
  "city-transit": "City Transit",
  "school-bus": "School Bus",
  converted: "Converted",
  "double-decker": "Double-Decker",
  "tour-bus": "Tour Bus",
  retired: "Retired",
  speedboat: "Speedboat",
  sailing: "Sailing",
  "fishing-rig": "Fishing Rig",
  yacht: "Luxury Yacht",
  restored: "Restored",
  docked: "Docked",
  rare: "Rare",
  commercial: "Commercial",
  "private-jet": "Private Jet",
  aerobatic: "Aerobatic",
  military: "Military",
  "prop-plane": "Prop Plane",
  grounded: "Grounded",
  civilian: "Civilian",
  rescue: "Rescue",
  "news-chopper": "News Chopper",
  utility: "Utility",
  private: "Private",
  "farm-ready": "Farm-Ready",
  compact: "Compact",
  rusty: "Rusty",
  steam: "Steam",
  modern: "Modern",
  freight: "Freight",
  passenger: "Passenger",
  "high-speed": "High-Speed",
  road: "Road",
  mountain: "Mountain",
  bmx: "BMX",
  fixie: "Fixie",
  electric: "Electric",
  "daily-use": "Daily Use",
  "eye-catching": "Eye-Catching",
  shuttle: "Shuttle",
  houseboat: "Houseboat",
  seaplane: "Seaplane",
  tour: "Tour",
  "row-crop": "Row-Crop",
  orchard: "Orchard",
  rugged: "Rugged",
  sporty: "Sporty",
  moped: "Moped",
  kick: "Kick",
  commuter: "Commuter",
  retro: "Retro",
  construction: "Construction",
  industrial: "Industrial",
  snow: "Snow",
  water: "Water",
  "mint-in-box": "Mint in Box",
  carded: "Carded",
  loose: "Loose",
  "limited-edition": "Limited Edition",
  "treasure-hunt": "Treasure Hunt",
  "chase-variant": "Chase Variant",
  "first-edition": "First Edition",
  "error-casting": "Error Casting",
};

const TYPES = {
  car: ["pristine", "modified", "classic", "slammed", "track-ready", "daily-driver", "barn-find", "luxury", "rare-spec", "weathered"],
  motorcycle: ["pristine", "custom", "cafe-racer", "cruiser", "track-ready", "vintage", "adventure", "chopper", "daily-rider", "weathered"],
  truck: ["lifted", "offroad", "heavy-duty", "custom", "vintage", "daily-driver", "weathered", "pristine", "rare-spec", "luxury"],
  van: ["camper", "work-van", "shuttle", "pristine", "custom", "vintage", "daily-driver", "weathered", "luxury", "rare-spec"],
  bus: ["vintage", "city-transit", "school-bus", "converted", "pristine", "double-decker", "tour-bus", "weathered", "retired", "rare"],
  boat: ["pristine", "classic", "speedboat", "sailing", "fishing-rig", "yacht", "weathered", "houseboat", "docked", "rare"],
  airplane: ["vintage", "commercial", "private-jet", "aerobatic", "military", "pristine", "prop-plane", "seaplane", "grounded", "rare"],
  helicopter: ["tour", "military", "rescue", "news-chopper", "vintage", "pristine", "utility", "private", "weathered", "rare"],
  tractor: ["vintage", "rusty", "restored", "heavy-duty", "farm-ready", "compact", "utility", "row-crop", "rare", "orchard"],
  train: ["steam", "vintage", "modern", "freight", "passenger", "restored", "high-speed", "weathered", "retired", "rare"],
  bicycle: ["vintage", "custom", "road", "mountain", "bmx", "fixie", "electric", "pristine", "weathered", "rare"],
  scooter: ["electric", "moped", "kick", "vintage", "custom", "commuter", "retro", "pristine", "weathered", "rare"],
  utility: ["heavy-duty", "work-worn", "construction", "industrial", "compact", "rugged", "utility", "pristine", "weathered", "rare"],
  recreation: ["offroad", "custom", "electric", "snow", "water", "rugged", "sporty", "pristine", "weathered", "rare"],
  diecast: ["mint-in-box", "carded", "loose", "limited-edition", "treasure-hunt", "chase-variant", "first-edition", "error-casting", "custom", "rare"],
  default: ["pristine", "modified", "vintage", "rare", "weathered", "daily-use", "eye-catching", "luxury", "rugged", "sporty"],
};

export const MAX_VEHICLE_TRAITS = 5;

export function traitLabel(id) {
  return (
    LABELS[id] ||
    String(id || "")
      .replace(/-/g, " ")
      .replace(/\b\w/g, (c) => c.toUpperCase())
  );
}

function normalizeType(type) {
  const t = String(type || "").trim().toLowerCase();
  if (!t) return "default";
  if (TYPES[t]) return t;
  const has = (...kw) => kw.some((k) => t.includes(k));
  if (has("bicycle", "pedal", "tricycle") || t === "bike") return "bicycle";
  if (has("scooter", "moped", "vespa")) return "scooter";
  if (has("motorcycle", "motorbike", "chopper")) return "motorcycle";
  if (has("pickup", "truck", "lorry", "semi")) return "truck";
  if (has("minivan", "van")) return "van";
  if (has("bus", "coach")) return "bus";
  if (has("golf cart", "golf-cart", "side-by-side", "sidebyside", "utv", "atv", "quad", "snowmobile", "jet ski", "jet-ski", "jetski", "buggy", "kart", "go-kart", "recreation")) return "recreation";
  if (has("forklift", "excavator", "bulldozer", "backhoe", "loader", "skid", "crane", "telehandler", "construction", "bobcat", "digger", "utility")) return "utility";
  if (has("boat", "ship", "yacht", "vessel", "watercraft")) return "boat";
  if (has("plane", "jet", "aircraft", "airliner")) return "airplane";
  if (has("helicopter", "rotor")) return "helicopter";
  if (has("tractor")) return "tractor";
  if (has("train", "locomotive", "tram", "rail")) return "train";
  if (has("suv", "sedan", "coupe", "hatchback", "convertible", "wagon", "car")) return "car";
  return "default";
}

// [{ id, label }] pills appropriate for a given vehicle type.
export function traitsForType(type) {
  const key = normalizeType(type);
  return (TYPES[key] || TYPES.default).map((id) => ({ id, label: LABELS[id] || id }));
}
