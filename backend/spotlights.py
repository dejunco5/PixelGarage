"""Vehicle of the Week: a deterministic weekly category spotlight. Scanning a
matching vehicle during the active week earns bonus XP and the reusable
"Spotlight Spotter" badge. Rotation is derived from the ISO week number, so it's
zero-maintenance and stable for everyone."""
import re
from datetime import datetime, timezone

from badges import (
    JDM, GERMAN, ITALIAN, AMERICAN, EXOTIC, EV, BRITISH, FRENCH, KOREAN, SWEDISH,
)

# Curated kei-car model keywords by make (associated data for the fuzzy "Kei"
# category). Matching is make + case-insensitive model-keyword substring.
KEI_MODELS = {
    "suzuki": ["alto", "wagon r", "wagonr", "jimny", "cappuccino", "cervo", "lapin",
               "hustler", "every", "carry", "spacia", "mr wagon", "kei", "twin"],
    "honda": ["n-box", "n box", "nbox", "n-one", "n one", "n-wgn", "n wgn", "life",
              "beat", "acty", "that's", "thats", "s660", "today", "z", "vamos", "life dunk"],
    "daihatsu": ["mira", "move", "tanto", "copen", "hijet", "cast", "wake", "esse",
                 "naked", "max", "opti", "midget", "atrai", "taft"],
    "nissan": ["dayz", "roox", "otti", "moco", "pino", "kix", "clipper"],
    "mazda": ["carol", "flair", "scrum", "az-1", "az1", "autozam", "spiano", "laputa"],
    "subaru": ["sambar", "vivio", "r2", "r1", "pleo", "stella", "rex", "dias"],
    "mitsubishi": ["minica", "ek", "ek wagon", "town box", "i-miev", "i miev",
                   "pajero mini", "toppo", "bravo", "minicab"],
    "toyota": ["pixis"],
    "autozam": ["az-1", "az1", "carol", "scrum"],
}

_MARQUE_SETS = {
    "jdm": JDM, "german": GERMAN, "italian": ITALIAN, "american": AMERICAN,
    "exotic": EXOTIC, "british": BRITISH, "french": FRENCH, "korean": KOREAN,
    "swedish": SWEDISH,
}

# Keyword lists matched against the free-text `body_type` field (substring).
_BODY_KEYWORDS = {
    "suv": ["suv", "crossover", "cuv", "off-road", "offroad"],
    "coupe": ["coupe", "coupé", "fastback", "hardtop"],
    "convertible": ["convertible", "cabriolet", "roadster", "spider", "spyder", "drop"],
    "hatchback": ["hatch", "liftback"],
    "wagon": ["wagon", "estate", "touring", "shooting brake"],
    "pickup": ["pickup", "pick-up", "ute", "crew cab"],
}

CLASSIC_AGE = 25          # earliest year this many years ago (or older) => classic
YOUNGTIMER_MIN = 15       # youngtimer / modern classic band [15, 24]
YOUNGTIMER_MAX = 24
FRESH_MAX_AGE = 1         # brand new: current or last model year

# Rotating catalogue (weekly). `kind` + `params` drive matching. Order only
# affects the deterministic rotation index, not behaviour.
SPOTLIGHTS = [
    # --- Marque categories -------------------------------------------------
    {"id": "jdm", "label": "JDM of the Week", "kind": "marque", "params": "jdm",
     "blurb": "Japanese marques rule the road this week. Collect a JDM icon."},
    {"id": "german", "label": "German Marque of the Week", "kind": "marque", "params": "german",
     "blurb": "Precision engineering is featured — find a German marque."},
    {"id": "italian", "label": "Italian Marque of the Week", "kind": "marque", "params": "italian",
     "blurb": "La dolce vita — Italian marques are in the spotlight this week."},
    {"id": "exotic", "label": "Supercar of the Week", "kind": "marque", "params": "exotic",
     "blurb": "Exotic supercars are the stars. Bag one if you can find it."},
    {"id": "american", "label": "American Iron of the Week", "kind": "marque", "params": "american",
     "blurb": "Stars, stripes and V8s — collect an American marque this week."},
    {"id": "british", "label": "British Marque of the Week", "kind": "marque", "params": "british",
     "blurb": "From Jaguar to Rolls — spot a British marque this week."},
    {"id": "french", "label": "French Marque of the Week", "kind": "marque", "params": "french",
     "blurb": "Chic and quirky — find a French marque this week."},
    {"id": "korean", "label": "Korean Marque of the Week", "kind": "marque", "params": "korean",
     "blurb": "Hyundai, Kia, Genesis — Korean marques take the stage."},
    {"id": "swedish", "label": "Swedish Marque of the Week", "kind": "marque", "params": "swedish",
     "blurb": "Safe, fast, Scandinavian — spot a Swedish marque this week."},

    # --- Vehicle types (one per canonical type) ----------------------------
    {"id": "motorcycle", "label": "Motorcycle of the Week", "kind": "type", "params": "motorcycle",
     "blurb": "Two wheels take the spotlight — scan a motorcycle this week."},
    {"id": "scooter", "label": "Scooter of the Week", "kind": "type", "params": "scooter",
     "blurb": "Vespas, mopeds and e-scooters buzz into focus this week."},
    {"id": "bicycle", "label": "Bicycle of the Week", "kind": "type", "params": "bicycle",
     "blurb": "Pedal power is featured — spot a bicycle this week."},
    {"id": "truck", "label": "Truck of the Week", "kind": "type", "params": "truck",
     "blurb": "Big rigs and pickups are featured — collect a truck."},
    {"id": "van", "label": "Van of the Week", "kind": "type", "params": "van",
     "blurb": "Vans and people-movers roll into the spotlight this week."},
    {"id": "bus", "label": "Bus of the Week", "kind": "type", "params": "bus",
     "blurb": "All aboard — coaches and buses are featured this week."},
    {"id": "boat", "label": "Boat of the Week", "kind": "type", "params": "boat",
     "blurb": "Set sail — watercraft are in the spotlight this week."},
    {"id": "utility", "label": "Heavy Machinery of the Week", "kind": "type", "params": "utility",
     "blurb": "Excavators, forklifts and cranes take the spotlight this week."},
    {"id": "tractor", "label": "Tractor of the Week", "kind": "type", "params": "tractor",
     "blurb": "Down on the farm — spot a tractor this week."},
    {"id": "recreation", "label": "Powersport of the Week", "kind": "type", "params": "recreation",
     "blurb": "ATVs, karts and snowmobiles are featured — go find one."},
    {"id": "airplane", "label": "Aircraft of the Week", "kind": "type", "params": "airplane",
     "blurb": "Look to the skies — airplanes are in the spotlight this week."},
    {"id": "helicopter", "label": "Helicopter of the Week", "kind": "type", "params": "helicopter",
     "blurb": "Rotors up — spot a helicopter this week."},
    {"id": "train", "label": "Train of the Week", "kind": "type", "params": "train",
     "blurb": "On the rails — locomotives and trams are featured this week."},

    # --- Body styles (car body_type) --------------------------------------
    {"id": "suv", "label": "SUV of the Week", "kind": "body", "params": "suv",
     "blurb": "High-riders take over — spot an SUV or crossover this week."},
    {"id": "coupe", "label": "Coupe of the Week", "kind": "body", "params": "coupe",
     "blurb": "Sleek two-doors are featured — find a coupe this week."},
    {"id": "convertible", "label": "Drop-Top of the Week", "kind": "body", "params": "convertible",
     "blurb": "Roof down, sun out — spot a convertible or roadster this week."},
    {"id": "hatchback", "label": "Hot Hatch of the Week", "kind": "body", "params": "hatchback",
     "blurb": "Small but mighty — collect a hatchback this week."},
    {"id": "wagon", "label": "Wagon of the Week", "kind": "body", "params": "wagon",
     "blurb": "Long-roof love — spot a wagon or estate this week."},
    {"id": "pickup", "label": "Pickup of the Week", "kind": "body", "params": "pickup",
     "blurb": "Beds and brawn — find a pickup this week."},

    # --- Fuzzy / age-based -------------------------------------------------
    {"id": "ev", "label": "EV of the Week", "kind": "ev",
     "blurb": "Electric rides are in the spotlight — plug in and collect one this week."},
    {"id": "kei", "label": "Kei Car of the Week", "kind": "kei",
     "blurb": "Tiny Japanese kei cars take the stage. Spot one of these pint-sized legends."},
    {"id": "classic", "label": "Classic Car of the Week", "kind": "age", "min": CLASSIC_AGE,
     "blurb": "Vintage metal is trending — scan a true classic (25+ years old)."},
    {"id": "youngtimer", "label": "Youngtimer of the Week", "kind": "age",
     "min": YOUNGTIMER_MIN, "max": YOUNGTIMER_MAX,
     "blurb": "Modern classics from ~15–25 years ago are featured. Find a youngtimer."},
    {"id": "fresh", "label": "Fresh Off the Lot", "kind": "age", "max": FRESH_MAX_AGE,
     "blurb": "Brand-new metal only — spot a current-year (or last-year) model this week."},
]


def _norm(v):
    return (v or "").strip().lower()


def week_key(dt=None):
    dt = dt or datetime.now(timezone.utc)
    iso = dt.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def active_spotlight(dt=None):
    """The spotlight for the current ISO week (deterministic rotation)."""
    dt = dt or datetime.now(timezone.utc)
    idx = dt.isocalendar()[1] % len(SPOTLIGHTS)
    return SPOTLIGHTS[idx]


def _earliest_year(rec):
    for field in ("year", "year_range"):
        m = re.search(r"(19|20)\d{2}", str(rec.get(field) or ""))
        if m:
            return int(m.group(0))
    return None


def _age(rec, now=None):
    yr = _earliest_year(rec)
    if not yr:
        return None
    return (now or datetime.now(timezone.utc)).year - yr


def is_kei(rec):
    make = _norm(rec.get("make"))
    model = _norm(rec.get("model"))
    kws = KEI_MODELS.get(make)
    return bool(kws and any(k in model for k in kws))


def is_classic(rec, now=None):
    age = _age(rec, now)
    return age is not None and age >= CLASSIC_AGE


def matches_spotlight(rec, spot=None):
    spot = spot or active_spotlight()
    kind = spot["kind"]
    if kind == "ev":
        return _norm(rec.get("make")) in EV
    if kind == "kei":
        return is_kei(rec)
    if kind == "age":
        age = _age(rec)
        if age is None:
            return False
        if age < spot.get("min", 0):
            return False
        if "max" in spot and age > spot["max"]:
            return False
        return True
    if kind == "marque":
        return _norm(rec.get("make")) in _MARQUE_SETS.get(spot.get("params"), set())
    if kind == "type":
        return _norm(rec.get("vehicle_type")) == spot.get("params")
    if kind == "body":
        body = _norm(rec.get("body_type"))
        return any(k in body for k in _BODY_KEYWORDS.get(spot.get("params"), []))
    return False
