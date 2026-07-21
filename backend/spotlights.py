"""Vehicle of the Week: a deterministic weekly category spotlight. Scanning a
matching vehicle during the active week earns bonus XP and the reusable
"Spotlight Spotter" badge. Rotation is derived from the ISO week number, so it's
zero-maintenance and stable for everyone."""
import re
from datetime import datetime, timezone

from badges import JDM, GERMAN, ITALIAN, AMERICAN, EXOTIC, EV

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

# Rotating catalogue (weekly). kind + params drive matching.
SPOTLIGHTS = [
    {"id": "ev", "label": "EV of the Week", "kind": "ev",
     "blurb": "Electric rides are in the spotlight — plug in and collect one this week."},
    {"id": "kei", "label": "Kei Car of the Week", "kind": "kei",
     "blurb": "Tiny Japanese kei cars take the stage. Spot one of these pint-sized legends."},
    {"id": "classic", "label": "Classic Car of the Week", "kind": "classic",
     "blurb": "Vintage metal is trending — scan a true classic (25+ years old)."},
    {"id": "jdm", "label": "JDM of the Week", "kind": "marque", "params": "jdm",
     "blurb": "Japanese marques rule the road this week. Collect a JDM icon."},
    {"id": "german", "label": "German Marque of the Week", "kind": "marque", "params": "german",
     "blurb": "Precision engineering is featured — find a German marque."},
    {"id": "exotic", "label": "Supercar of the Week", "kind": "marque", "params": "exotic",
     "blurb": "Exotic supercars are the stars. Bag one if you can find it."},
    {"id": "motorcycle", "label": "Motorcycle of the Week", "kind": "type", "params": "motorcycle",
     "blurb": "Two wheels take the spotlight — scan a motorcycle this week."},
    {"id": "truck", "label": "Truck of the Week", "kind": "type", "params": "truck",
     "blurb": "Big rigs and pickups are featured — collect a truck."},
    {"id": "boat", "label": "Boat of the Week", "kind": "type", "params": "boat",
     "blurb": "Set sail — watercraft are in the spotlight this week."},
    {"id": "italian", "label": "Italian Marque of the Week", "kind": "marque", "params": "italian",
     "blurb": "La dolce vita — Italian marques are featured this week."},
]

_MARQUE_SETS = {
    "jdm": JDM, "german": GERMAN, "italian": ITALIAN, "american": AMERICAN, "exotic": EXOTIC,
}

CLASSIC_AGE = 25  # a vehicle is "classic" once its earliest year is this many years old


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


def is_kei(rec):
    make = _norm(rec.get("make"))
    model = _norm(rec.get("model"))
    kws = KEI_MODELS.get(make)
    return bool(kws and any(k in model for k in kws))


def is_classic(rec, now=None):
    yr = _earliest_year(rec)
    if not yr:
        return False
    year_now = (now or datetime.now(timezone.utc)).year
    return (year_now - yr) >= CLASSIC_AGE


def matches_spotlight(rec, spot=None):
    spot = spot or active_spotlight()
    kind = spot["kind"]
    if kind == "ev":
        return _norm(rec.get("make")) in EV
    if kind == "kei":
        return is_kei(rec)
    if kind == "classic":
        return is_classic(rec)
    if kind == "marque":
        return _norm(rec.get("make")) in _MARQUE_SETS.get(spot.get("params"), set())
    if kind == "type":
        return _norm(rec.get("vehicle_type")) == spot.get("params")
    return False
