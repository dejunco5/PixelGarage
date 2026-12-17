import uuid
from conftest import tsuser, mdb, _track, now

def mk_lm(name, lat=52.075, lng=-1.016667, country="United Kingdom", category="race_tracks", **extra):
    lid = _track("landmarks", "id", f"tscheck-p28lm-{uuid.uuid4().hex[:8]}")
    mdb.landmarks.insert_one({"id": lid, "name": name, "name_words": [w.lower() for w in name.split()],
        "category": category, "categories": [category], "country": country, "continent": "Europe", "city": "X",
        "lat": lat, "lng": lng, "geo": {"type": "Point", "coordinates": [lng, lat]},
        "checkin": {"mode": "point", "radius_m": 1500, "accuracy_cap_m": 100, "waypoints": []},
        "heart_count": 0, "checkin_count": 0, "last_checkin_at": None, "created_at": now(), **extra})
    return lid

def checkin(c, lid, lat=52.075, lng=-1.016667):
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": lat, "lng": lng, "accuracy": 10})
    _track("landmark_checkins", "landmark_id", lid)
    return r

def test_detail_about_facts():
    lid = mk_lm("Tscheck Silver Ring", about="Para one. Para two.", about_source="wikipedia",
                enwiki="https://en.wikipedia.org/wiki/X", facts=[{"key": "opened", "label": "Opened", "value": "1948"}])
    r = tsuser().get(f"/landmarks/{lid}"); assert r.status_code == 200, r.text
    j = r.json(); assert j["about"].startswith("Para one") and j["facts"][0]["value"] == "1948", j

def test_feed_newest_private_and_sorts():
    m, p = tsuser(), tsuser()
    mdb.users.update_one({"user_id": p.user_id}, {"$set": {"preferences.profileVisibility": "private"}})
    a, b = mk_lm("Tscheck Aaa Track"), mk_lm("Tscheck Zzz Track", lat=48.0, lng=11.0, country="Germany")
    assert checkin(m, a).status_code == 200
    assert checkin(p, b, 48.0, 11.0).status_code == 200
    items = m.get("/landmarks/checkins", params={"sort": "newest", "q": "tscheck"}).json()["items"]
    assert items[0]["landmark_id"] == b and items[0].get("user_private") and "user_name" not in items[0], items[0]
    assert items[1]["landmark_id"] == a and items[1]["user_id"] == m.user_id
    old = m.get("/landmarks/checkins", params={"sort": "oldest", "q": "tscheck"}).json()["items"]
    assert [i["landmark_id"] for i in old].index(a) < [i["landmark_id"] for i in old].index(b)
    az = [i["name"] for i in m.get("/landmarks/checkins", params={"sort": "name", "q": "tscheck"}).json()["items"]]
    assert az == sorted(az), az
    near = m.get("/landmarks/checkins", params={"sort": "nearest", "q": "tscheck", "lat": 48.0, "lng": 11.0}).json()["items"]
    assert near[0]["landmark_id"] == b, near
    de = m.get("/landmarks/checkins", params={"country": "Germany", "q": "tscheck"}).json()["items"]
    assert {i["landmark_id"] for i in de} == {b}

def test_admin_hide_restore():
    m, adm = tsuser(), tsuser(admin=True)
    lid = mk_lm("Tscheck Hidden Ring")
    assert checkin(m, lid).status_code == 200
    xp0 = mdb.users.find_one({"user_id": m.user_id}).get("xp")
    assert m.post(f"/admin/landmarks/{lid}/hide").status_code == 403  # non-admin refused
    r = adm.post(f"/admin/landmarks/{lid}/hide"); assert r.status_code == 200, r.text
    assert m.get(f"/landmarks/{lid}").status_code == 404
    assert lid not in [i["id"] for i in m.get("/landmarks", params={"q": "tscheck hidden", "sort": "name"}).json()["items"]]
    assert lid not in [i["landmark_id"] for i in m.get("/landmarks/checkins", params={"q": "tscheck"}).json()["items"]]
    assert checkin(tsuser(), lid).status_code == 403
    pp = m.get("/landmarks/passport").json()
    st = [s for s in pp["stamps"] if s["landmark_id"] == lid]
    assert st and st[0]["removed"] is True, pp
    assert mdb.users.find_one({"user_id": m.user_id}).get("xp") == xp0
    assert adm.post(f"/admin/landmarks/{lid}/restore").status_code == 200
    j = m.get(f"/landmarks/{lid}").json(); assert j["checkin_count"] == 1, j
    assert lid in [i["landmark_id"] for i in m.get("/landmarks/checkins", params={"q": "tscheck"}).json()["items"]]
