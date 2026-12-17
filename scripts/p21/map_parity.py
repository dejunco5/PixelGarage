"""Phase 21 map parity (Q-66): a full-world viewport at street level shows exactly the pins the database holds for
the map's filters (community vehicles / routes with a point, upcoming events), same ids and positions; at every
lower zoom, pins + cluster counts add up to the same total, with no clusters of 1. (The old capped endpoints this
first compared against were removed.)
  python3 scripts/p21/map_parity.py"""
import asyncio
import sys

import requests

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
WORLD = "w=-180&s=-85&e=180&n=85"


def pos(rows):
    return {r["id"]: (round(r["lat"], 6), round(r["lng"], 6)) for r in rows}




async def truth():
    from routes import mapview
    from core.db import db
    scans = await db.car_records.find({**mapview._scan_base({}, False), "geo": {"$exists": True}}, {"_id": 0, "id": 1, "lat": 1, "lng": 1}).to_list(None)
    routes = await db.routes.aggregate([{"$match": {**mapview._route_base({}, False), "start": {"$exists": True}}},
                                        {"$project": mapview._ROUTE_PIN}]).to_list(None)
    evs = await db.events.aggregate([{"$match": {**mapview._event_base(), "geo": {"$exists": True}}},
                                     {"$project": mapview._EVENT_PIN}]).to_list(None)
    return {"scans": pos(scans), "routes": pos(routes), "events": pos(mapview._event_pins(evs))}


old = asyncio.run(truth())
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
