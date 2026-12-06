"""Per-vehicle rarity scoring. Rarity is relative to how common a make+model is
across the community, with a boost for exotic/prestige marques and liveries.
Turns collecting into a more game-like loop."""
from badges import EXOTIC, GERMAN, JDM, EV

_BLANK = {"", "none", "n/a", "na", "null", "unknown"}


def compute_rarity(count, make, vehicle_type=None, livery=None):
    """Return a rarity dict {tier, score, count} for a vehicle.

    `count` is how many of this make+model exist across the community
    (including this one). Fewer copies -> rarer."""
    if str(vehicle_type or "").strip().lower() == "diecast":
        return None

    count = max(1, int(count or 1))
    if count <= 1:
        base = 62
    elif count == 2:
        base = 50
    elif count == 3:
        base = 42
    elif count <= 5:
        base = 34
    elif count <= 10:
        base = 24
    elif count <= 20:
        base = 14
    else:
        base = 6

    mk = (make or "").lower().strip()
    boost = 0
    if mk in EXOTIC:
        boost += 38
    elif mk in GERMAN or mk in JDM:
        boost += 10
    if mk in EV:
        boost += 8
    if livery and str(livery).strip().lower() not in _BLANK:
        boost += 6

    score = min(100, base + boost)
    if score >= 82:
        tier = "legendary"
    elif score >= 62:
        tier = "epic"
    elif score >= 42:
        tier = "rare"
    elif score >= 24:
        tier = "uncommon"
    else:
        tier = "common"
    return {"tier": tier, "score": score, "count": count}
