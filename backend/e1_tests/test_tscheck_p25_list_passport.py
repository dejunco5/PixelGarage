from conftest import tsuser
from p25_helpers import mk_landmark


def test_category_filter_and_nearest():
    c = tsuser()
    near = mk_landmark("near", lat=10.0, lng=10.0, category="space")
    far = mk_landmark("farsp", lat=10.5, lng=10.0, category="space")
    rt = mk_landmark("rt", lat=10.01, lng=10.0, category="race_tracks")
    items = c.get("/landmarks", params={"sort": "nearest", "lat": 10.0, "lng": 10.0, "category": "space"}).json()["items"]
    ids = [i["id"] for i in items]
    assert rt not in ids and all(i["category"] == "space" for i in items)
    assert ids.index(near) < ids.index(far)
    d = [i["distance_km"] for i in items]
    assert d == sorted(d)
    for s in ("loved", "visited", "recent"):
        r = c.get("/landmarks", params={"sort": s, "category": "space"})
        assert r.status_code == 200 and all(i["category"] == "space" for i in r.json()["items"])
    assert c.get("/landmarks", params={"sort": "nearest"}).status_code == 400


def test_passport_totals_and_empty():
    c = tsuser()
    assert c.get("/landmarks/passport").json()["totals"] == {"stamps": 0, "countries": 0, "continents": 0}
    a = mk_landmark("pa", lat=20.0, lng=20.0, country="Chad", continent="Africa")
    b = mk_landmark("pb", lat=30.0, lng=30.0, country="Egypt", continent="Africa")
    for lid, (la, ln) in ((a, (20.0, 20.0)), (b, (30.0, 30.0))):
        assert c.post(f"/landmarks/{lid}/checkin", json={"lat": la, "lng": ln}).status_code == 200
    p = c.get("/landmarks/passport").json()
    assert p["totals"] == {"stamps": 2, "countries": 2, "continents": 1}
