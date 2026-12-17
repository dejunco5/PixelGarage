"""Phase 21 follow-up: every cluster tap must reach a zoom where the cluster splits (2+ pieces) or, for items at one
spot, street level where they fan out. API-level sweep over the current data: for each cluster in views from world
level down, simulate the client's tap (MapPage ClusterMarker: max(zoom + 1, expand_zoom), centred on the bounds) on a
390x560 and a 1440x700 map, then ask /map/view for that view and check the members are no longer one cluster.
Usage: python3 scripts/p21/split_check.py [base_url]   (default http://localhost:8001; read-only)."""
import math
import sys

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001").rstrip("/")
SIZES = [(390, 560), (1440, 700)]
STREET = 17


def merc_y(lat):
    r = math.radians(max(-85, min(85, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def lat_of(y):
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))


def view(lat, lng, zoom, w, h):
    """The bbox a w x h map shows centred on (lat, lng) at `zoom` (web mercator, 256px tiles)."""
    world = 256 * 2 ** zoom
    cx, cy = (lng + 180) / 360 * world, merc_y(lat) * world
    west, east = (cx - w / 2) / world * 360 - 180, (cx + w / 2) / world * 360 - 180
    north, south = lat_of(max(0, cy - h / 2) / world), lat_of(min(world, cy + h / 2) / world)
    return {"w": max(-540, west), "e": min(540, east), "s": max(-90, south), "n": min(90, north), "zoom": zoom}


_S = requests.Session()


def get(params):
    r = _S.get(f"{BASE}/api/map/view", params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def members_split(c, ans):
    """True if no single cluster in `ans` still holds the tapped cluster's whole bounds and count."""
    s, w, n, e = c["bounds"]
    for k in ans["clusters"]:
        ks, kw, kn, ke = k["bounds"]
        if k["count"] >= c["count"] and ks <= s and kw <= w and kn >= n and ke >= e:
            return False
    return True


def main():
    fails, checked = [], 0
    for (W, H) in SIZES:
        queue = [(20.0, 0.0, 2)]
        seen = set()
        while queue:
            lat, lng, z = queue.pop()
            ans = get(view(lat, lng, z, W, H))
            for c in sorted(ans["clusters"], key=lambda c: -c["count"])[:6]:
                s, w, n, e = c["bounds"]
                key = (W, round(s, 5), round(w, 5), round(n, 5), round(e, 5), c["count"])
                if key in seen:
                    continue
                seen.add(key)
                target = max(z + 1, min(c.get("expand_zoom") or STREET, STREET))
                after = get(view((s + n) / 2, (w + e) / 2, target, W, H))
                checked += 1
                if after["clustered"] and not members_split(c, after):
                    fails.append(f"{W}px z{z} -> z{target}: cluster of {c['count']} at {c['lat']:.4f},{c['lng']:.4f} did not split")
                elif target < STREET:
                    queue.append(((s + n) / 2, (w + e) / 2, target))
    print(f"checked {checked} cluster taps; {len(fails)} stopped short")
    for f in fails[:20]:
        print("  FAIL", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
