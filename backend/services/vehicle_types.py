"""Canonical vehicle-type normalization.

The recognition model is told to return one of 15 canonical types, but it
occasionally emits a body-style or synonym instead (e.g. "SUV", "Crossover",
"Pickup", "Sedan"). Those non-canonical values break the Garage/Community type
filters, the Profile type breakdown, and badge counting. This module coerces
whatever the model returns back onto the canonical set before we persist it.

Keep CANONICAL_TYPES in sync with:
- services/ai.py recognition prompt enum
- badges.py _TYPES
- frontend/src/lib/vehicleTypes.js VEHICLE_TYPES
"""

CANONICAL_TYPES = (
    "Car", "Motorcycle", "Scooter", "Bicycle", "Truck", "Van", "Bus",
    "Utility", "Tractor", "Recreation", "Boat", "Aircraft",
    "Train", "Spacecraft", "Other",
)

_CANON_BY_LOWER = {t.lower(): t for t in CANONICAL_TYPES}

# Common body-styles / synonyms the model may return, mapped to the canonical type.
_SYNONYMS = {
    # Car body styles
    "suv": "Car", "crossover": "Car", "cuv": "Car", "sedan": "Car",
    "coupe": "Car", "coupé": "Car", "hatchback": "Car", "hot hatch": "Car",
    "convertible": "Car", "cabriolet": "Car", "roadster": "Car", "wagon": "Car",
    "estate": "Car", "saloon": "Car", "sports car": "Car", "supercar": "Car",
    "hypercar": "Car", "muscle car": "Car", "limousine": "Car", "limo": "Car",
    "hardtop": "Car", "liftback": "Car", "fastback": "Car", "microcar": "Car",
    "ute": "Car",
    # Trucks
    "pickup": "Truck", "pickup truck": "Truck", "pick-up": "Truck",
    "lorry": "Truck", "semi": "Truck", "semi truck": "Truck", "semi-truck": "Truck",
    "big rig": "Truck", "rig": "Truck", "hauler": "Truck", "tanker": "Truck",
    "dump truck": "Truck", "box truck": "Truck", "flatbed": "Truck",
    "tractor trailer": "Truck", "18-wheeler": "Truck",
    # Vans
    "minivan": "Van", "cargo van": "Van", "camper van": "Van", "campervan": "Van",
    "panel van": "Van", "people mover": "Van", "mpv": "Van", "microbus": "Van",
    # Buses
    "coach": "Bus", "double decker": "Bus", "double-decker": "Bus",
    "school bus": "Bus", "minibus": "Bus", "trolley": "Bus", "trolleybus": "Bus",
    # Scooters
    "moped": "Scooter", "vespa": "Scooter", "e-scooter": "Scooter",
    "electric scooter": "Scooter", "kick scooter": "Scooter",
    # Motorcycles
    "motorbike": "Motorcycle", "motor bike": "Motorcycle", "bike": "Motorcycle",
    "dirt bike": "Motorcycle", "cruiser": "Motorcycle", "chopper": "Motorcycle",
    "sportbike": "Motorcycle", "sport bike": "Motorcycle", "cafe racer": "Motorcycle",
    # Bicycles
    "bicycle": "Bicycle", "pushbike": "Bicycle", "bmx": "Bicycle",
    "mountain bike": "Bicycle", "road bike": "Bicycle", "e-bike": "Bicycle",
    "tricycle": "Bicycle",
    # Boats
    "yacht": "Boat", "sailboat": "Boat", "speedboat": "Boat", "ship": "Boat",
    "watercraft": "Boat", "canoe": "Boat", "kayak": "Boat", "dinghy": "Boat",
    "catamaran": "Boat", "ferry": "Boat", "houseboat": "Boat",
    # Aircraft
    "jet": "Aircraft", "airliner": "Aircraft", "plane": "Aircraft",
    "aircraft": "Aircraft", "aeroplane": "Aircraft", "seaplane": "Aircraft",
    "biplane": "Aircraft", "glider": "Aircraft", "propeller plane": "Aircraft",
    "chopper (heli)": "Aircraft", "rotorcraft": "Aircraft", "gyrocopter": "Aircraft",
    "airplane": "Aircraft", "helicopter": "Aircraft", "drone": "Aircraft", "uav": "Aircraft",
    "hot air balloon": "Aircraft", "balloon": "Aircraft", "airship": "Aircraft", "blimp": "Aircraft",
    "zeppelin": "Aircraft", "hang glider": "Aircraft", "paraglider": "Aircraft", "sailplane": "Aircraft",
    # Spacecraft
    "rocket": "Spacecraft", "spaceship": "Spacecraft", "space shuttle": "Spacecraft",
    "spaceplane": "Spacecraft", "satellite": "Spacecraft", "space capsule": "Spacecraft",
    "capsule": "Spacecraft", "lander": "Spacecraft", "rover": "Spacecraft",
    "space probe": "Spacecraft", "probe": "Spacecraft", "launch vehicle": "Spacecraft",
    # Trains
    "locomotive": "Train", "tram": "Train", "streetcar": "Train",
    "subway": "Train", "metro": "Train", "monorail": "Train", "railcar": "Train",
    "cable car": "Train", "funicular": "Train",
    # Utility / construction
    "forklift": "Utility", "excavator": "Utility", "bulldozer": "Utility",
    "dozer": "Utility", "backhoe": "Utility", "loader": "Utility",
    "wheel loader": "Utility", "skid steer": "Utility", "skid-steer": "Utility",
    "bobcat": "Utility", "crane": "Utility", "telehandler": "Utility",
    "street sweeper": "Utility", "digger": "Utility",
    # Recreation / powersport
    "golf cart": "Recreation", "utv": "Recreation", "side by side": "Recreation",
    "side-by-side": "Recreation", "atv": "Recreation", "quad": "Recreation",
    "quad bike": "Recreation", "snowmobile": "Recreation", "jet ski": "Recreation",
    "jetski": "Recreation", "personal watercraft": "Recreation", "pwc": "Recreation",
    "go kart": "Recreation", "go-kart": "Recreation", "kart": "Recreation",
    "dune buggy": "Recreation", "buggy": "Recreation",
    # Toy / scale-model words: the toy flag is set separately (looks_toy); default the type to Car
    "diecast": "Car", "die-cast": "Car", "die cast": "Car", "toy car": "Car", "model car": "Car",
    # Non-vehicle sentinel stays as-is (handled by caller before this is reached)
}


def normalize_vehicle_type(raw) -> str:
    """Coerce a raw model-supplied vehicle_type onto the canonical set.

    Returns a canonical Title-case type. Unknown-but-vehicle values fall back to
    "Other" so they remain visible in type filters rather than becoming an
    unsupported orphan category like "SUV".
    """
    s = str(raw or "").strip()
    if not s:
        return "Car"
    low = s.lower()
    if low in _CANON_BY_LOWER:
        return _CANON_BY_LOWER[low]
    if low in _SYNONYMS:
        return _SYNONYMS[low]
    # Loose contains-match for compound phrases the map didn't cover exactly.
    for key, canon in _SYNONYMS.items():
        if key in low:
            return canon
    return "Other"


_TOY_WORDS = ("diecast", "die-cast", "die cast", "toy", "scale model", "model car", "hot wheels",
              "matchbox", "majorette", "tomica", "lego", "1:64", "1/64", "1:43", "1/43", "1:24",
              "1/24", "1:18", "1/18")


def looks_toy(raw) -> bool:
    """True when a raw model-supplied type string names a toy (legacy "Diecast" etc.)."""
    low = str(raw or "").strip().lower()
    return bool(low) and any(w in low for w in _TOY_WORDS)


def flag(v) -> bool:
    """Coerce an AI/JSON boolean-ish value."""
    return v is True or str(v).strip().lower() in ("true", "yes", "1")


def is_toy(r) -> bool:
    return bool((r or {}).get("is_toy"))


def is_fictional(r) -> bool:
    return bool((r or {}).get("is_fictional"))


def kind_of(r) -> str:
    """'toy' | 'fictional' | '' (real). A toy of a fictional vehicle is a toy."""
    return "toy" if is_toy(r) else "fictional" if is_fictional(r) else ""


# Mongo match for real (non-toy, non-fictional) vehicles.
REAL_ONLY = {"is_toy": {"$ne": True}, "is_fictional": {"$ne": True}}
