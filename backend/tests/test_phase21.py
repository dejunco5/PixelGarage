"""Phase 21 scalability round B (REQ-239..250): precomputed boards and stats, viewport map + clusters, route payloads
without GPS points, events list via stored series_end, migrations flag, Redis-first rate limits, login_attempts TTL,
client timeouts, word-prefix search, normalised count keys, and multipart photo intake."""
import asyncio
import base64
import io
import json
import math
import os
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone

import requests
from PIL import Image

from conftest import CAR_JPG, seed_car_record
from test_phase12 import API, _db, _users, _run, _cleanup_user, _event

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)
WORLD = "w=-180&s=-85&e=180&n=85"
_S = requests.Session()  # keep-alive: the test box has a small ephemeral port range


def _ids(rows):
    return {r["id"] for r in rows}


def _expected_pins():
    """Ground truth from the database with the map's own filters: every community vehicle / route / upcoming
    event that has a map point (what a whole-world street-level view must show)."""
    from routes import mapview

    async def q(db):
        scans = await db.car_records.distinct("id", {**mapview._scan_base({}, False), "geo": {"$exists": True}})
        routes = await db.routes.distinct("id", {**mapview._route_base({}, False), "start": {"$exists": True}})
        evs = await db.events.aggregate([{"$match": {**mapview._event_base(), "geo": {"$exists": True}}},
                                         {"$project": mapview._EVENT_PIN}]).to_list(None)
        # Phase 25: the fourth layer joins the same clustering.
        landmarks = await db.landmarks.distinct("id")
        return {"scans": set(scans), "routes": set(routes), "events": {e["id"] for e in mapview._event_pins(evs)},
                "landmarks": set(landmarks)}
    return _db(q)


def test_map_view_high_zoom_shows_every_pin_and_low_zoom_counts_add_up():
    old = _expected_pins()
    # A few Antarctic passes lie beyond the map's ±85°: never a pin in the world view, but a coarse cell may count them.
    polar = set(_db(lambda db: db.landmarks.distinct("id", {"$or": [{"lat": {"$lt": -85}}, {"lat": {"$gt": 85}}]})))
    # Coarse cells near the edge can have their centre past it, so allow for landmarks above 80° in the counts.
    edge = len(_db(lambda db: db.landmarks.distinct("id", {"$or": [{"lat": {"$lt": -80}}, {"lat": {"$gt": 80}}]})))
    hi = _S.get(f"{API}/map/view?{WORLD}&zoom=18").json()
    assert hi["clustered"] is False and hi["clusters"] == []
    for k in old:
        assert _ids(hi["pins"][k]) == (old[k] - polar if k == "landmarks" else old[k]), k
        assert all("points" not in p and "path" not in p for p in hi["pins"][k])
    # Low zooms read the precomputed cluster pyramid (refreshed each minute): drop it so this request rebuilds it.
    _db(lambda db: db.precomputed.delete_one({"_id": "map:cells"}))
    total = sum(len(v) for v in old.values())
    for z in range(0, 18):
        v = _S.get(f"{API}/map/view?{WORLD}&zoom={z}").json()
        ids = [(k, p["id"]) for k, ps in v["pins"].items() for p in ps]
        assert len(ids) == len(set(ids)), z  # no pin twice
        for k in old:  # every item is exactly once: its own pin, or counted in one cluster
            shown = len(v["pins"][k]) + sum(c["kinds"].get(k, 0) for c in v["clusters"])
            slack = edge if k == "landmarks" else 0
            assert len(old[k]) - slack <= shown <= len(old[k]), (z, k)
        assert total - edge <= sum(c["count"] for c in v["clusters"]) + len(ids) <= total, z
        for c in v["clusters"]:
            s, w, n, e = c["bounds"]
            assert c["count"] >= 2 and sum(c["kinds"].values()) == c["count"], (z, c)  # never a cluster of 1
            assert s <= c["lat"] <= n and w <= c["lng"] <= e and z < c["expand_zoom"] <= 17


def test_cluster_bbox_holds_exactly_its_members_and_splits_at_expand_zoom():
    _db(lambda db: db.precomputed.delete_one({"_id": "map:cells"}))
    import random
    # Original layers at every sample zoom; with the ~6.5k landmarks (Phase 25) a fixed random sample of clusters.
    cases = [(z, "scans,routes,events", None) for z in (2, 5, 9, 12)] + [(z, "scans,routes,events,landmarks", 15) for z in (2, 6, 11)]
    for z, layers, sample in cases:
        found = _S.get(f"{API}/map/view?{WORLD}&zoom={z}&layers={layers}").json()["clusters"]
        for c in (random.Random(z).sample(found, min(sample, len(found))) if sample else found):
            s, w, n, e = c["bounds"]
            eps = 1e-7
            box = f"w={w - eps}&s={s - eps}&e={e + eps}&n={n + eps}"
            close = _S.get(f"{API}/map/view?{box}&zoom=17&layers={layers}").json()
            # The bbox is the members' extent: zoomed right in, exactly the cluster's members are inside it.
            assert {k: len(v) for k, v in close["pins"].items() if v} == {k: c["kinds"][k] for k in c["kinds"]}, (z, c)
            at = _S.get(f"{API}/map/view?{box}&zoom={c['expand_zoom']}&layers={layers}").json()
            parts = len(at["clusters"]) + sum(len(v) for v in at["pins"].values())
            if c["expand_zoom"] < 17:
                assert parts >= 2, (z, c)  # it has split by its expand zoom


def test_combine_one_pass_over_kinds():
    from routes.mapview import _combine, expand_zoom, _cell_xy

    def st(n, lat, lng, one=None):
        return {"n": n, "slat": lat * n, "slng": lng * n, "s": lat, "w": lng, "N": lat, "e": lng, "one": one}
    cells = {"scans": {(1, 1): st(1, 10, 10, {"id": "a"}), (2, 2): st(1, 20, 20, {"id": "b"})},
             "routes": {(2, 2): st(1, 20.001, 20.001, {"id": "r"}), (3, 3): st(2, 30, 30)},
             "events": {(4, 4): st(1, 40, 40, {"id": "e"})}}
    pins, clusters = _combine(cells, 5)
    assert pins == {"scans": [{"id": "a"}], "routes": [], "events": [{"id": "e"}]}
    assert [(c["count"], c["kinds"]) for c in clusters] == [(2, {"scans": 1, "routes": 1}), (2, {"routes": 2})]
    mixed = clusters[0]
    assert mixed["bounds"] == [20, 20, 20.001, 20.001] and mixed["expand_zoom"] == expand_zoom(mixed["bounds"], 5)
    z = mixed["expand_zoom"]
    assert _cell_xy(20, 20, z) != _cell_xy(20.001, 20.001, z) and _cell_xy(20, 20, z - 1) == _cell_xy(20.001, 20.001, z - 1)
    assert expand_zoom([1, 1, 1, 1], 3) == 17  # identical points only separate at street level


def test_map_view_bbox_antimeridian_focus_and_bad_bounds():
    emails, (s,) = _users(1)
    try:
        uid = s.get(f"{API}/auth/me").json()["user_id"]
        a = seed_car_record(uid, visibility="public", lat=10.0, lng=179.5, geo={"type": "Point", "coordinates": [179.5, 10.0]})
        b = seed_car_record(uid, visibility="public", lat=10.0, lng=-179.5, geo={"type": "Point", "coordinates": [-179.5, 10.0]})
        far = seed_car_record(uid, visibility="public", lat=10.0, lng=100.0, geo={"type": "Point", "coordinates": [100.0, 10.0]})
        r = s.get(f"{API}/map/view?w=179&s=9&e=181&n=11&zoom=18&layers=scans").json()  # crosses the antimeridian
        got = _ids(r["pins"]["scans"])
        assert a["id"] in got and b["id"] in got and far["id"] not in got
        assert set(r["pins"]) == {"scans"}
        # A focused pin always comes back as a pin, even when its cell would cluster.
        r = s.get(f"{API}/map/view?w=170&s=0&e=190&n=20&zoom=12&layers=scans&mine=true&focus_id={a['id']}").json()
        assert a["id"] in _ids(r["pins"]["scans"]) and sum(c["count"] for c in r["clusters"]) + len(r["pins"]["scans"]) == 2
        mine = s.get(f"{API}/map/view?{WORLD}&zoom=18&mine=true").json()
        assert _ids(mine["pins"]["scans"]) == {a["id"], b["id"], far["id"]} and mine["pins"]["events"] == []
        assert s.get(f"{API}/map/view?w=10&s=0&e=5&n=1&zoom=3").status_code == 400
        near = s.get(f"{API}/map/nearest?lat=10&lng=179.9&layers=scans&mine=true").json()
        assert [x["id"] for x in near][:2] == [a["id"], b["id"]] or [x["id"] for x in near][:2] == [b["id"], a["id"]]
        assert near == sorted(near, key=lambda x: x["dist"])
        home = s.get(f"{API}/map/home").json()
        assert home["has"]["scans"] == 1 and home["mine"]["scans"] == 1
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_route_payloads_drop_points_and_path_loads_for_popup():
    emails, (s,) = _users(1)
    try:
        pts = [{"lat": 37.7 + i * 0.001, "lng": -122.4 + i * 0.001} for i in range(300)]
        r = s.post(f"{API}/routes", json={"name": "P21 Coast Loop", "points": pts, "distance_km": 3.0, "duration_sec": 600,
                                         "visibility": "public", "source": "manual"})
        assert r.status_code == 200, r.text
        rid = r.json()["id"]
        stored = _db(lambda db: db.routes.find_one({"id": rid}, {"_id": 0, "path": 1, "name_words": 1}))
        assert len(stored["path"]) == 50 and stored["name_words"] == ["coast", "loop", "p21"]
        mine = s.get(f"{API}/routes").json()
        row = next(x for x in mine if x["id"] == rid)
        assert "points" not in row and len(row["path"]) == 50 and "name_words" not in row
        feed = _S.get(f"{API}/routes/feed?q=coa%20LO").json()
        assert rid in _ids(feed) and all("points" not in x for x in feed)
        assert rid not in _ids(_S.get(f"{API}/routes/feed?q=oast").json())  # word-prefix, not substring
        assert _S.get(f"{API}/map/route-path/{rid}").json()["path"] == stored["path"]
        s.put(f"{API}/routes/{rid}/visibility", json={"visibility": "private"})
        assert _S.get(f"{API}/map/route-path/{rid}").status_code == 404
        assert s.get(f"{API}/map/route-path/{rid}").status_code == 200  # the owner still sees it
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_series_end_matches_occurrence_and_events_list_scopes():
    from routes.events import series_end, _occurrence
    random.seed(7)
    now = datetime.now(timezone.utc)
    for _ in range(300):
        start = now + timedelta(hours=random.randint(-24 * 200, 24 * 30))
        rec = random.choice(["none", "weekly", "monthly", "biweekly"])
        doc = {"start_at": start.isoformat(), "end_at": (start + timedelta(hours=random.choice([1, 5]))).isoformat() if random.random() < 0.8 else None,
               "recurrence": rec, "event_tz": "UTC",
               "recurrence_until": (start + timedelta(days=random.randint(-5, 120))).isoformat() if rec != "none" and random.random() < 0.6 else None}
        assert (now.isoformat() > series_end(doc)) == _occurrence(doc, now)[2], doc
    emails, (s,) = _users(1)
    try:
        uid = s.get(f"{API}/auth/me").json()["user_id"]
        past, soon = _event(uid, -10), _event(uid, 3)  # seeded without series_end: still placed by the exact check
        up = _ids(_S.get(f"{API}/events?scope=upcoming").json()["events"])
        gone = _ids(_S.get(f"{API}/events?scope=past").json()["events"])
        assert soon["id"] in up and past["id"] not in up and past["id"] in gone
        r = s.post(f"{API}/events", json={"title": "P21 Meet", "type": "Meet", "start_at": (now + timedelta(days=2)).isoformat(),
                                         "location": {"name": "Lot", "address": "1 Main St", "lat": 37.7, "lng": -122.4}, "visibility": "public"})
        if r.status_code == 200:
            ev = r.json()
            assert "series_end" not in ev and "geo" not in ev
            raw = _db(lambda db: db.events.find_one({"id": ev["id"]}, {"_id": 0, "series_end": 1, "geo": 1}))
            assert raw["series_end"] > now.isoformat() and raw["geo"]["coordinates"] == [-122.4, 37.7]
            assert ev["id"] in _ids(_S.get(f"{API}/map/view?{WORLD}&zoom=18&layers=events").json()["pins"]["events"])
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_in_process_precompute_migrations_and_rate_limits():
    asyncio.run(_in_process())
    lb = _S.get(f"{API}/community/leaderboards").json()
    assert set(lb) == {"collectors", "explorers", "diverse", "badges", "quests", "landmarks", "me"} and all(len(lb[k]) <= 5 for k in lb if k != "me")


async def _in_process():
    """Run app code on this test's own event loop: a fresh Mongo client and Redis client swapped into every
    loaded module for the duration, then closed (other tests' loops never touch them)."""
    from motor.motor_asyncio import AsyncIOMotorClient
    import core.cache as cache
    from motor.motor_asyncio import AsyncIOMotorDatabase
    client = AsyncIOMotorClient(os.environ["MONGO_URL"])
    fresh = client[os.environ["DB_NAME"]]
    # Every module holding a Motor database (whichever client/loop it came from) gets this test's one.
    patched = {m: m.db for m in list(sys.modules.values())
               if isinstance(getattr(m, "db", None), AsyncIOMotorDatabase) and (getattr(m, "__name__", "") or "").split(".")[0]
               in ("core", "routes", "services", "server")}
    saved_redis = cache._redis
    for m in patched:
        m.db = fresh
    cache._redis = None
    try:
        await _boards_match_full_recompute()
        await _migrations_and_rate_limits()
    finally:
        for m, original in patched.items():
            m.db = original
        if cache._redis is not None:
            await cache._redis.aclose()
        cache._redis = saved_redis
        from services import precompute
        precompute._cold.clear()
        client.close()


async def _boards_match_full_recompute():
    if True:
        from services import precompute
        from routes import community
        boards = await precompute.refresh("community:boards")
        rows = await community._compute_leaderboard_rows(None)
        for k in community._LB_KEYS:
            ranked = [r for r in rows[k][0] if (r.get("value") or 0) > 0]
            assert boards[k] == [precompute.fmt_row(r, rows[k][1]) for r in ranked[:5]], k
            import core.db as core_db
            n = await core_db.db.lb_ranks.count_documents({"board": k})
            assert n == len(ranked), k
            for i, r in enumerate(ranked[:50]):
                d = await core_db.db.lb_ranks.find_one({"_id": f"{k}:{r['_id']}"})
                assert d["rank"] == i + 1 and d["value"] == precompute.fmt_row(r, rows[k][1])["value"]
        stats = await precompute.refresh("community:stats")
        assert stats == await community._compute_community_stats(None)
        # The map cluster pyramid adds up to every pin at each precomputed zoom.
        from routes import mapview
        await precompute.refresh("map:cells")
        n_scans = await core_db.db.car_records.count_documents({**mapview._scan_base({}, False), "geo": {"$exists": True}})
        for z in (0, 4, mapview.PYRAMID_ZOOM):
            got = await core_db.db.map_cells.aggregate([{"$match": {"z": z}},
                                                {"$group": {"_id": None, "n": {"$sum": "$layers.scans.n"}}}]).to_list(1)
            assert (got[0]["n"] if got else 0) == n_scans, z


async def _migrations_and_rate_limits():
    if True:
        from core.migrations import run_once
        from core.db import db
        from core.ratelimit import _over, reset_rate
        name, calls = f"test_p21_{uuid.uuid4().hex[:6]}", []

        async def fn():
            calls.append(1)
        try:
            assert await run_once(name, fn) is True and await run_once(name, fn) is False and calls == [1]
        finally:
            await db.migrations.delete_one({"_id": name})
        coll, key, now = "geo_rate_events", f"test-{uuid.uuid4().hex[:6]}", datetime.now(timezone.utc)
        try:
            hits = [await _over(coll, "ip", key, 10, 3, now) for _ in range(5)]
            assert hits == [False, False, False, True, True]
            # Redis is up in preview, so nothing lands in the Mongo fallback collection.
            if os.environ.get("REDIS_URL"):
                assert await db[coll].count_documents({"ip": key}) == 0
        finally:
            await reset_rate(coll)


def test_ttl_timeouts_indexes_and_normalised_count_keys():
    from core.db import client
    from core.filters import facet_key
    opts = client.options.pool_options
    assert client.options.server_selection_timeout == 5 and opts.connect_timeout == 5 and opts.socket_timeout == 30
    idx = _db(lambda db: db.login_attempts.index_information())
    assert idx["login_attempts_ttl"]["expireAfterSeconds"] == 30 * 24 * 3600
    for coll, name in (("car_records", "vehicle_search_words"), ("routes", "route_search_words"), ("users", "user_search_words"),
                       ("events", "events_list"), ("events", "events_geo"), ("lb_ranks", "lb_ranks_board")):
        assert name in _db(lambda db, c=coll: db[c].index_information()), name
    assert facet_key("type", q="  Porsche   911 ") == facet_key("type", q="911 porsche")
    assert facet_key("color", trait="classic,jdm") == facet_key("color", trait="jdm, classic")
    assert _db(lambda db: db.migrations.count_documents({})) >= 18


def _jpeg(w, h):
    out = io.BytesIO()
    Image.new("RGB", (w, h), (200, 40, 40)).save(out, "JPEG", quality=90)
    return out.getvalue()


def test_multipart_intake_limits_and_identical_small_photos():
    from services.images import validate_image_bytes, MAX_INTAKE_EDGE
    small = open(CAR_JPG, "rb").read()
    assert validate_image_bytes(small) == base64.b64encode(small).decode()  # web-sized photos pass unchanged
    big = Image.open(io.BytesIO(base64.b64decode(validate_image_bytes(_jpeg(5000, 3000)))))
    assert max(big.size) <= MAX_INTAKE_EDGE and big.size[0] > big.size[1]
    emails, (s,) = _users(1)
    try:
        meta = json.dumps({"vehicle_type": "Car", "make": " ", "model": "x"})
        up = lambda data, name="p.jpg", mime="image/jpeg": s.post(  # noqa: E731
            f"{API}/capture/manual/upload", files={"image": (name, data, mime)}, data={"payload": meta}, headers={"Content-Type": None})
        assert up(b"not an image", "x.txt", "text/plain").status_code == 400
        assert up(b"\xff" * (9 * 1024 * 1024 + 1)).status_code == 413
        r = up(small)
        assert r.status_code == 400 and "make and model" in r.text  # image accepted; stops at the blank make
        assert s.post(f"{API}/capture/manual/upload", files={"image": ("p.jpg", small, "image/jpeg")},
                      data={"payload": "{not json"}, headers={"Content-Type": None}).status_code == 422
        r = s.post(f"{API}/recognize/upload", files={"image": ("p.jpg", small, "image/jpeg")}, data={"payload": "{}"},
                   headers={"Content-Type": None})
        assert r.status_code == 403 and r.json()["detail"]["code"] == "own_key_required"
    finally:
        for e in emails:
            _run(_cleanup_user(e))


def test_cluster_tap_always_reaches_a_splitting_zoom_at_cell_edges():
    """Regression (owner: taps sometimes stopped short): corners on a cell edge never count as a split, so the
    tap zoom is one where the server's own grouping really separates the members (or street level, where
    same-spot pins fan out)."""
    from routes import mapview
    z0, lat = 14, 48.85
    scale = (2 ** z0) * 256 / mapview.CELL_PX
    edge_lng = math.floor((2.35 + 180) / 360 * scale) / scale * 360 - 180  # a zoom-14 cell edge near Paris
    on_edge = [lat, edge_lng - 1e-10, lat, edge_lng + 1e-10]
    assert mapview.expand_zoom(on_edge, 10) == mapview.MAX_CLUSTER_ZOOM, "edge straddle is not a split"
    clear = [lat, edge_lng - 0.004, lat, edge_lng + 0.004]
    z = mapview.expand_zoom(clear, 8)
    assert 8 < z < mapview.MAX_CLUSTER_ZOOM and mapview._splits(clear, z)
    for z_tap in range(9, 17):  # every tap zoom it returns is a real split for the Python twin too
        b = [lat, 2.3 + z_tap * 1e-3, lat + 1e-4, 2.3 + z_tap * 1e-3 + 2e-4]
        ez = mapview.expand_zoom(b, z_tap)
        assert ez == mapview.MAX_CLUSTER_ZOOM or mapview._cell_xy(b[0], b[1], ez) != mapview._cell_xy(b[2], b[3], ez)

    ids = [f"lm_QSPLIT{i}" for i in range(4)]
    pts = [(lat, edge_lng - 1e-10), (lat, edge_lng + 1e-10), (lat + 0.0004, 2.4012), (lat + 0.0004, 2.4019)]

    async def seed(db):
        await db.landmarks.delete_many({"id": {"$in": ids}})
        await db.landmarks.insert_many([{"id": i, "name": f"Split {i}", "category": "garages", "lat": a, "lng": o,
                                         "geo": {"type": "Point", "coordinates": [o, a]}, "heart_count": 0,
                                         "checkin_count": 0, "created_at": "2026-01-01T00:00:00+00:00"}
                                        for i, (a, o) in zip(ids, pts)])
    _db(seed)
    try:
        for a, b in ((0, 1), (2, 3)):
            s, n = min(pts[a][0], pts[b][0]) - 1e-6, max(pts[a][0], pts[b][0]) + 1e-6
            w, e = min(pts[a][1], pts[b][1]) - 1e-6, max(pts[a][1], pts[b][1]) + 1e-6
            box = f"w={w}&s={s}&e={e}&n={n}&layers=landmarks"
            v = _S.get(f"{API}/map/view?{box}&zoom=10").json()
            c = next(c for c in v["clusters"] if c["count"] == 2)
            at = _S.get(f"{API}/map/view?{box}&zoom={c['expand_zoom']}").json()
            shown = {p["id"] for p in at["pins"]["landmarks"]}
            assert not any(k["count"] == 2 for k in at["clusters"]) and {ids[a], ids[b]} <= shown, (a, c, at)
    finally:
        _db(lambda db: db.landmarks.delete_many({"id": {"$in": ids}}))


def test_mine_shows_own_events_and_approved_suggestions():
    """Mine (owner, 2026-12): own captures/routes, events the member hosts, and landmarks they suggested that were
    approved; curated landmarks and other members' events stay hidden. Clusters count only those."""
    emails, (s, other) = _users(2)
    pt = {"lat": -61.5, "lng": -150.5, "geo": {"type": "Point", "coordinates": [-150.5, -61.5]}, "series_end": None}
    mine_ev, their_ev = _event(s.user_id, 3, **pt), _event(other.user_id, 3, **pt)
    lms = [{"id": f"lm_p21mine{i}", "name": f"P21 Mine {i}", "category": "race_tracks", "lat": -61.5, "lng": -150.5,
            "geo": pt["geo"], **extra} for i, extra in enumerate(
        [{"source": "member", "creator_id": s.user_id}, {"source": "curated"}, {"source": "member", "creator_id": other.user_id}])]
    _db(lambda db: db.landmarks.insert_many([dict(x) for x in lms]))
    try:
        box = "w=-151&s=-62&e=-150&n=-61"
        r = s.get(f"{API}/map/view?{box}&zoom=18&mine=true").json()
        assert [e["id"] for e in r["pins"]["events"]] == [mine_ev["id"]]
        assert [x["id"] for x in r["pins"]["landmarks"]] == ["lm_p21mine0"]
        everyone = s.get(f"{API}/map/view?{box}&zoom=18").json()
        assert {e["id"] for e in everyone["pins"]["events"]} >= {mine_ev["id"], their_ev["id"]}
        assert {x["id"] for x in everyone["pins"]["landmarks"]} >= {x["id"] for x in lms}
        c = s.get(f"{API}/map/view?{box}&zoom=3&mine=true").json()
        assert sum(k["count"] for k in c["clusters"]) + sum(len(v) for v in c["pins"].values()) == 2, "clusters count only mine"
        near = s.get(f"{API}/map/nearest?lat=-61.5&lng=-150.5&layers=events,landmarks&mine=true").json()
        assert {x["id"] for x in near} == {mine_ev["id"], "lm_p21mine0"}
        home = s.get(f"{API}/map/home").json()
        assert home["mine"]["events"] == 1 and home["mine"]["landmarks"] == 1
    finally:
        _db(lambda db: db.landmarks.delete_many({"id": {"$in": [x["id"] for x in lms]}}))
        _db(lambda db: db.events.delete_many({"id": {"$in": [mine_ev["id"], their_ev["id"]]}}))
        for e in emails:
            _run(_cleanup_user(e))
