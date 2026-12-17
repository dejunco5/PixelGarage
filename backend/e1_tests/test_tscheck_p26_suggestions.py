from conftest import tsuser, mdb
from p26_helpers import lvl5_user, suggest, track_landmark, SILVERSTONE


def test_level_gate_403():
    c = tsuser()
    assert c.get("/landmark-suggestions/eligibility").json()["eligible"] is False
    r = suggest(c, "gate")
    assert r.status_code == 403, r.text
    assert mdb.landmark_suggestions.count_documents({"user_id": c.user_id}) == 0


def test_submit_validation_and_mine():
    c = lvl5_user()
    r = suggest(c, "short", reason="tooshort10")
    assert r.status_code == 422, r.text
    r = suggest(c, "ok")
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    items = c.get("/landmark-suggestions/mine").json()["items"]
    assert [i["status"] for i in items if i["id"] == sid] == ["pending"]
    assert len(items) == 1


def test_duplicates_silverstone():
    from p25_helpers import mk_landmark
    mk_landmark("Silverstone", lat=SILVERSTONE[0], lng=SILVERSTONE[1])
    c = lvl5_user()
    items = c.get("/landmark-suggestions/duplicates", params={"lat": SILVERSTONE[0] + 0.001, "lng": SILVERSTONE[1]}).json()["items"]
    assert any("Silverstone" in i["name"] and i["kind"] == "landmark" for i in items), items
    # server doesn't block near-duplicates
    assert suggest(c, "dup", lat=SILVERSTONE[0], lng=SILVERSTONE[1], category="race_tracks").status_code == 200


def test_pending_limit_and_privacy():
    c = lvl5_user()
    sids = [suggest(c, f"lim{i}", lat=10 + i, lng=10).json()["id"] for i in range(3)]
    r = suggest(c, "lim4", lat=20, lng=10)
    assert r.status_code == 429 and "3 suggestions" in r.text
    other = tsuser()
    assert all(i["id"] not in sids for i in other.get("/landmark-suggestions/mine").json()["items"])
    assert other.delete(f"/landmark-suggestions/{sids[0]}").status_code == 404
    assert other.get("/admin/landmark-suggestions").status_code == 403
    d = other.get("/landmark-suggestions/duplicates", params={"lat": 10, "lng": 10}).json()["items"]
    assert all(x.get("id") is None for x in d if x["kind"] == "suggestion")
    assert mdb.landmark_suggestions.find_one({"id": sids[0]})["status"] == "pending"


def test_admin_approve_xp_and_repeat():
    c = lvl5_user()
    s1 = suggest(c, "ap1", lat=51.3, lng=-0.6).json()["id"]
    s2 = suggest(c, "ap2", lat=51.31, lng=-0.61).json()["id"]
    adm = tsuser(admin=True)
    assert c.post(f"/admin/landmark-suggestions/{s1}/approve", json={}).status_code == 403
    q = adm.get("/admin/landmark-suggestions").json()["items"]
    row = next(i for i in q if i["id"] == s1)
    assert "duplicates" in row and row["suggester"]["level"] >= 5
    r = adm.post(f"/admin/landmark-suggestions/{s1}/approve", json={"category": "garages"})
    assert r.status_code == 200, r.text
    lm = r.json(); track_landmark(lm["id"])
    assert lm["category"] == "garages" and lm["creator_id"] == c.user_id
    xp1 = mdb.users.find_one({"user_id": c.user_id})["xp"]
    assert adm.post(f"/admin/landmark-suggestions/{s1}/approve", json={}).status_code == 409
    assert mdb.users.find_one({"user_id": c.user_id})["xp"] == xp1
    lm2 = adm.post(f"/admin/landmark-suggestions/{s2}/approve", json={}).json(); track_landmark(lm2["id"])
    assert mdb.users.find_one({"user_id": c.user_id})["xp"] == xp1 + 50
    n = mdb.notifications.find_one({"user_id": c.user_id, "title": "Landmark approved!"})
    assert n is not None
    d = c.get(f"/landmarks/{lm['id']}")
    assert d.status_code == 200, d.text
    # check-in works once
    r = c.post(f"/landmarks/{lm['id']}/checkin", json={"lat": 51.3, "lng": -0.6, "accuracy": 10})
    assert r.status_code == 200, r.text
    assert c.post(f"/landmarks/{lm['id']}/checkin", json={"lat": 51.3, "lng": -0.6, "accuracy": 10}).status_code == 409


def test_reject_and_withdraw():
    c = lvl5_user()
    s1 = suggest(c, "rj", lat=40, lng=1).json()["id"]
    s2 = suggest(c, "wd", lat=41, lng=1).json()["id"]
    adm = tsuser(admin=True)
    assert adm.post(f"/admin/landmark-suggestions/{s1}/reject", json={"reason": "Already listed"}).status_code == 200
    mine = {i["id"]: i for i in c.get("/landmark-suggestions/mine").json()["items"]}
    assert mine[s1]["status"] == "rejected" and mine[s1]["reject_reason"] == "Already listed"
    n = mdb.notifications.find_one({"user_id": c.user_id, "type": "landmark_review"})
    assert "Already listed" in n["body"] if "body" in n else True
    assert c.delete(f"/landmark-suggestions/{s2}").status_code == 200
    assert s2 not in {i["id"] for i in c.get("/landmark-suggestions/mine").json()["items"]}
    assert s2 not in {i["id"] for i in adm.get("/admin/landmark-suggestions").json()["items"]}
