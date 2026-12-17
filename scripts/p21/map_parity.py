"""Phase 21 map parity (Q-66): a full-world viewport at high zoom shows exactly the pins of the old capped endpoints
(/map/points, /map/routes, /events/map), same ids and positions. Low zoom: cluster counts + pins add up to the same total.
  python3 scripts/p21/map_parity.py"""
import requests

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
WORLD = "w=-180&s=-85&e=180&n=85"


def pos(rows):
    return {r["id"]: (round(r["lat"], 6), round(r["lng"], 6)) for r in rows}


old = {"scans": pos(requests.get(f"{BASE}/map/points").json()),
       "routes": pos(requests.get(f"{BASE}/map/routes").json()),
       "events": pos(requests.get(f"{BASE}/events/map").json())}
bad = 0
hi = requests.get(f"{BASE}/map/view?{WORLD}&zoom=18").json()
for k in old:
    new = pos(hi["pins"][k])
    if new != old[k]:
        bad += 1
        print("DIFF", k, "missing", sorted(set(old[k]) - set(new)), "extra", sorted(set(new) - set(old[k])))
for z in range(0, 18):
    lo = requests.get(f"{BASE}/map/view?{WORLD}&zoom={z}").json()
    for k in old:
        total = len(lo["pins"][k]) + sum(c["kinds"].get(k, 0) for c in lo["clusters"])
        if total != len(old[k]) or len(_ids := [p["id"] for p in lo["pins"][k]]) != len(set(_ids)):
            bad += 1
            print("DIFF zoom", z, k, total, "!=", len(old[k]))
    if any(c["count"] < 2 for c in lo["clusters"]):
        bad += 1
        print("DIFF zoom", z, "cluster of 1")
print(f"map parity: {sum(len(v) for v in old.values())} pins, {bad} difference(s)")
