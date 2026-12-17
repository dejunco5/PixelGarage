from conftest import tsuser, mdb
from p25_helpers import mk_landmark
from p27_helpers import seed_ci, badges

def test_collection_progress_targets():
    c = tsuser(); bm, _ = badges(c)
    assert bm["lm_col_f1"]["name"] == "Full Season" and bm["lm_col_f1"]["progress"]["target"] == 24
    assert bm["lm_col_route66"]["name"] == "Mother Road" and bm["lm_col_route66"]["progress"]["target"] == 33
    assert bm["lm_col_space"]["name"] == "Orbital Explorer" and bm["lm_col_space"]["progress"]["target"] == 22
    seed_ci(c.user_id, "lm_Q172851"); seed_ci(c.user_id, "lm_Q171288")
    bm, _ = badges(c); assert bm["lm_col_f1"]["progress"]["current"] == 2

def test_badges_sticky_after_checkins_deleted():
    c = tsuser(); lid = mk_landmark("p27sticky")
    seed_ci(c.user_id, "tscheck-s1", country="France"); seed_ci(c.user_id, "tscheck-s2", country="Germany")
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.0751, "lng": -1.0167, "accuracy": 10}); assert r.status_code == 200
    mdb.landmark_checkins.delete_many({"user_id": c.user_id})
    lid2 = mk_landmark("p27sticky2", category="space")  # trigger recompute with fewer stamps
    assert c.post(f"/landmarks/{lid2}/checkin", json={"lat": 52.0751, "lng": -1.0167, "accuracy": 10}).status_code == 200
    bm, _ = badges(c)
    for b in ("lm_countries_3", "lm_cat_race_tracks", "lm_stamps_1"): assert bm[b]["earned"], b
