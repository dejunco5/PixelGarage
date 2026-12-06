"""Viewer-aware visibility filters for community-facing data.

Guest/demo visitors browse a read-only view of the SAME live community data
that real signed-up users see. Guest accounts hold no data of their own, so
every viewer is filtered identically: real, non-guest records only.
"""


def known_filter(user, base=None):
    """Car-record filter for community feed / map / stats / leaderboards."""
    f = dict(base or {})
    # Real vehicles only (photo-only scans count too — sprites need billing on BYOK keys).
    f["vehicle_type"] = {"$nin": ["None", None]}
    f["collected"] = {"$ne": False}
    f["guest"] = {"$ne": True}
    f["owner_locked"] = {"$ne": True}
    return f


def route_filter(user, base=None):
    """Route filter for community route feed / map / stats."""
    f = dict(base or {})
    f["guest"] = {"$ne": True}
    f["owner_locked"] = {"$ne": True}
    return f


def user_filter(user, base=None):
    """User filter for leaderboards / driver counts."""
    f = dict(base or {})
    f["is_guest"] = {"$ne": True}
    f["is_locked"] = {"$ne": True}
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
