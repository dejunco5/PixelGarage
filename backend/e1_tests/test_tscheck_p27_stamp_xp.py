from conftest import tsuser, mdb
from p25_helpers import mk_landmark
from p27_helpers import badges

def test_first_checkin_xp_and_badges_repeat_409():
    c = tsuser(); lid = mk_landmark("p27xp", category="race_tracks")
    xp0 = badges(c)[1]["level"]
    u0 = mdb.users.find_one({"user_id": c.user_id})["xp"] if mdb.users.find_one({"user_id": c.user_id}).get("xp") is not None else 0
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.0751, "lng": -1.0167, "accuracy": 10})
    assert r.status_code == 200, r.text
    b = r.json(); assert b["xp_gained"] == 25
    new = {x["id"] if isinstance(x, dict) else x for x in b["new_badges"]}
    assert {"lm_cat_race_tracks", "lm_stamps_1"} <= new, new
    u1 = mdb.users.find_one({"user_id": c.user_id})["xp"]
    # +25 for the stamp plus 2 bronze badges (40 each)
    print("xp delta", u1 - u0)
    assert u1 - u0 == 25 + 80, (u0, u1)
    bm, _ = badges(c); assert bm["lm_cat_race_tracks"]["earned"] and bm["lm_cat_race_tracks"]["name"] == "Pit Lane Pass"
    assert bm["lm_stamps_1"]["earned"] and bm["lm_stamps_1"]["name"] == "First Stamp"
    r2 = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.0751, "lng": -1.0167, "accuracy": 10})
    assert r2.status_code == 409
    assert mdb.users.find_one({"user_id": c.user_id})["xp"] == u1
    # recompute: a further profile read must not change XP
    badges(c); assert mdb.users.find_one({"user_id": c.user_id})["xp"] == u1
