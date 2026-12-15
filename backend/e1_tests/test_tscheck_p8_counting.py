from conftest import tsuser, make_full_vehicle
from p8_helpers import plant, set_tz, local_at

def test_photo_only_scans_dont_count():
    c = tsuser(); set_tz(c, "UTC")
    plant(c, "p8count", "UTC", [1, 2, 3])
    make_full_vehicle("p8photo", c.user_id, collected=False, created_at=local_at("UTC", 0))
    s = c.get("/quests/today").json()["spotting_streak"]
    assert s["current"] == 3 and s["today_done"] is False, s
    assert c.get("/profile").json()["stats"]["spotting_streak"] == 3

def test_utc_minus8_2330_counts_for_local_day():
    c = tsuser(); tz = "Etc/GMT+8"; set_tz(c, tz)
    make_full_vehicle("p8tz", c.user_id, collected=True, created_at=local_at(tz, 1, 23, 30))
    make_full_vehicle("p8tz", c.user_id, collected=True, created_at=local_at(tz, 2, 23, 30))
    s = c.get("/quests/today").json()["spotting_streak"]
    # local days yesterday+day-before -> 2, not today
    assert s["current"] == 2 and s["today_done"] is False, s
    st = c.get("/profile").json()["stats"]
    assert st["spotting_streak_best"] == 2

def test_four_days_incl_today_and_lapsed():
    c = tsuser(); set_tz(c, "UTC"); plant(c, "p8four", "UTC", [0, 1, 2, 3])
    assert c.get("/quests/today").json()["spotting_streak"]["current"] == 4
    d = tsuser(); set_tz(d, "UTC"); plant(d, "p8lapse", "UTC", [2, 3, 4])
    s = d.get("/quests/today").json()["spotting_streak"]
    assert s["current"] == 0 and s["best"] == 3, s

def test_unauth_rejected():
    import httpx; from conftest import API
    assert httpx.get(f"{API}/quests/today").status_code in (401, 403)
