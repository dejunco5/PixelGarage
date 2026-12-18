"""Shared vehicle-category helpers (kei models, body-type keywords, classic age) used by quests and the weekly
challenge. The weekly "Vehicle of the Week" spotlight that used to live here was removed (owner, 2026-12)."""
import re
from datetime import datetime, timezone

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


def _norm(v):
    return (v or "").strip().lower()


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
