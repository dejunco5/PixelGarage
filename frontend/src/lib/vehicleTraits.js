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
};

const TYPES = {
  car: ["pristine", "modified", "classic", "slammed", "track-ready", "daily-driver", "barn-find", "luxury", "rare-spec", "weathered"],
  motorcycle: ["pristine", "custom", "cafe-racer", "cruiser", "track-ready", "vintage", "adventure", "chopper", "daily-rider", "weathered"],
  truck: ["lifted", "work-worn", "pristine", "offroad", "hauling", "custom", "vintage", "heavy-duty", "daily-driver", "weathered"],
  van: ["camper", "work-van", "pristine", "custom", "vintage", "daily-driver", "adventure-ready", "cargo", "weathered", "rare-spec"],
  bus: ["vintage", "city-transit", "school-bus", "converted", "pristine", "double-decker", "tour-bus", "weathered", "retired", "custom"],
  boat: ["pristine", "classic", "speedboat", "sailing", "fishing-rig", "yacht", "weathered", "restored", "docked", "rare"],
  airplane: ["vintage", "commercial", "private-jet", "aerobatic", "military", "pristine", "prop-plane", "restored", "grounded", "rare"],
  helicopter: ["civilian", "military", "rescue", "news-chopper", "vintage", "pristine", "utility", "private", "weathered", "rare"],
  tractor: ["vintage", "work-worn", "restored", "heavy-duty", "pristine", "farm-ready", "compact", "classic", "rusty", "rare"],
  train: ["steam", "vintage", "modern", "freight", "passenger", "restored", "high-speed", "weathered", "retired", "rare"],
  bicycle: ["vintage", "custom", "road", "mountain", "bmx", "fixie", "electric", "pristine", "weathered", "rare"],
  default: ["pristine", "modified", "vintage", "rare", "weathered", "custom", "classic", "restored", "daily-use", "eye-catching"],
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
  if (has("bicycle") || has("pedal")) return "bicycle";
  if (has("motorcycle", "moped", "scooter") || t === "bike") return "motorcycle";
  if (has("pickup", "truck", "lorry", "semi")) return "truck";
  if (has("minivan", "van")) return "van";
  if (has("bus", "coach")) return "bus";
  if (has("boat", "ship", "yacht", "vessel", "watercraft", "jet ski")) return "boat";
  if (has("plane", "jet", "aircraft", "airliner")) return "airplane";
  if (has("helicopter", "chopper", "rotor")) return "helicopter";
  if (has("tractor", "excavator", "bulldozer", "forklift", "digger")) return "tractor";
  if (has("train", "locomotive", "tram", "rail")) return "train";
  if (has("suv", "sedan", "coupe", "hatchback", "convertible", "wagon", "car")) return "car";
  return "default";
}

// [{ id, label }] pills appropriate for a given vehicle type.
export function traitsForType(type) {
  const key = normalizeType(type);
  return (TYPES[key] || TYPES.default).map((id) => ({ id, label: LABELS[id] || id }));
}
