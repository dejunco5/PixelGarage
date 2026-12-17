import time
from conftest import tsuser, mdb
from p27_helpers import seed_ci

def test_public_passport_card_and_private_hidden():
    a = tsuser(); v = tsuser()
    for i, (co, ct) in enumerate([("France", "Europe"), ("Japan", "Asia"), ("USA", "North America"), ("UK", "Europe")]):
        seed_ci(a.user_id, f"tscheck-pp{i}", country=co, continent=ct, when=f"2026-01-0{i+1}T00:00:00+00:00")
    r = v.get(f"/users/{a.user_id}/public"); assert r.status_code == 200, r.text
    pp = r.json()["passport"]
    assert (pp["stamps"], pp["countries"], pp["continents"]) == (4, 4, 3) and len(pp["latest"]) == 3
    assert pp["latest"][0]["landmark_id"] == "tscheck-pp3"
    mdb.users.update_one({"user_id": a.user_id}, {"$set": {"preferences.profileVisibility": "private"}})
    r = v.get(f"/users/{a.user_id}/public"); assert r.status_code in (200, 403, 404)
    if r.status_code == 200: assert not r.json().get("passport"), r.json().get("passport")

def test_explorers_board_landmarks_order_and_private():
    a, b, p = tsuser(), tsuser(), tsuser()
    for i in range(3): seed_ci(a.user_id, f"tscheck-la{i}", country="France")
    for i in range(3): seed_ci(b.user_id, f"tscheck-lb{i}", country=["France", "Japan", "USA"][i])
    for i in range(9): seed_ci(p.user_id, f"tscheck-lp{i}", private=True)
    def rank(c):
        me = c.get("/community/leaderboards").json()["me"]["landmarks"]
        return me.get("rank") if isinstance(me, dict) else me
    for _ in range(35):
        ra, rb = rank(a), rank(b)
        if ra and rb: break
        time.sleep(3)
    else:
        raise AssertionError(f"seeded members never ranked on the landmarks board: {ra} {rb}")
    assert rb < ra, (ra, rb)  # same stamps, more countries
    assert not rank(p), rank(p)
