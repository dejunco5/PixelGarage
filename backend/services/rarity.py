"""Per-vehicle rarity. Rarity reflects how rare AND collectible the REAL-WORLD
vehicle is, as assessed by AI at recognition time and stored on the record. It is
NOT based on community counts. Diecast toys and never-rated vehicles have no tier."""

_MYTHIC, _LEGENDARY, _EPIC, _RARE, _UNCOMMON = 95, 82, 62, 42, 24


TIER_RANGES = {
    "mythic": (_MYTHIC, 100), "legendary": (_LEGENDARY, _MYTHIC - 1), "epic": (_EPIC, _LEGENDARY - 1),
    "rare": (_RARE, _EPIC - 1), "uncommon": (_UNCOMMON, _RARE - 1), "common": (0, _UNCOMMON - 1),
}

# Mongo expression mapping a record's rarity_score to its tier id (null when unrated).
TIER_EXPR = {"$switch": {
    "branches": [{"case": {"$gte": ["$rarity_score", lo]}, "then": t}
                 for t, (lo, _) in TIER_RANGES.items()],
    "default": None,
}}


def coerce_score(v):
    """Best-effort 0-100 int from the AI output (int, float or numeric string)."""
    try:
        if v is None:
            return None
        return max(0, min(100, int(float(v))))
    except (TypeError, ValueError):
        return None


def tier_from_score(score):
    s = coerce_score(score) or 0
    if s >= _MYTHIC:
        return "mythic"
    if s >= _LEGENDARY:
        return "legendary"
    if s >= _EPIC:
        return "epic"
    if s >= _RARE:
        return "rare"
    if s >= _UNCOMMON:
        return "uncommon"
    return "common"


def rarity_from_ai(score, reason=None, vehicle_type=None):
    """Build a rarity dict {tier, score, reason} from the AI real-world score.
    Returns None for diecast toys or an unscored vehicle."""
    if str(vehicle_type or "").strip().lower() == "diecast":
        return None
    s = coerce_score(score)
    if s is None:
        return None
    return {"tier": tier_from_score(s), "score": s,
            "reason": (str(reason).strip() or None) if reason else None}


def rarity_from_record(r):
    """Read a record's stored AI rarity. None if diecast or never rated."""
    if not r:
        return None
    return rarity_from_ai(r.get("rarity_score"), r.get("rarity_reason"), r.get("vehicle_type"))
