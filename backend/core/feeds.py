"""Viewer-aware visibility filters for community-facing data.

Demo/guest visitors see ONLY curated static demo personas (persona=True).
Real signed-up users never see personas or guest clones.
"""


def _is_guest(user) -> bool:
    return bool(user and user.get("is_guest"))


def known_filter(user, base=None):
    """Car-record filter for community feed / map / stats / leaderboards."""
    f = dict(base or {})
    f["sprite_image"] = {"$ne": None}
    f["collected"] = {"$ne": False}
    if _is_guest(user):
        f["persona"] = True
    else:
        f["guest"] = {"$ne": True}
        f["persona"] = {"$ne": True}
    return f


def route_filter(user, base=None):
    """Route filter for community route feed / map / stats."""
    f = dict(base or {})
    if _is_guest(user):
        f["persona"] = True
    else:
        f["guest"] = {"$ne": True}
        f["persona"] = {"$ne": True}
    return f


def user_filter(user, base=None):
    """User filter for leaderboards / driver counts."""
    f = dict(base or {})
    if _is_guest(user):
        f["persona"] = True
    else:
        f["is_guest"] = {"$ne": True}
        f["persona"] = {"$ne": True}
    return f


def distance_km(lat1, lng1, lat2, lng2):
    """Great-circle distance in km; used for 'nearest me' feed sorting."""
    import math
    if None in (lat1, lng1, lat2, lng2):
        return float("inf")
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lng / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))
