from conftest import tsuser
from p8_helpers import plant, set_tz

def test_delete_middle_day_recomputes_and_badges_agree():
    c = tsuser(); set_tz(c, "UTC")
    ids = plant(c, "p8del", "UTC", list(range(7)))
    p = c.get("/profile").json()
    assert p["stats"]["spotting_streak_best"] == 7
    prog = {b["id"]: b for b in p["badges"]}
    assert prog["streak_7"]["progress"]["current"] == 7, prog["streak_7"]
    r = c.delete(f"/garage/{ids[3]}"); assert r.status_code == 200, r.text
    p = c.get("/profile").json(); st = p["stats"]; prog = {b["id"]: b for b in p["badges"]}
    assert st["spotting_streak"] == 3 and st["spotting_streak_best"] == 3, st
    assert prog["streak_3"]["progress"]["current"] == 3 or prog["streak_3"]["earned"]
    assert prog["streak_7"]["progress"]["current"] == st["spotting_streak_best"], prog["streak_7"]
    assert c.get("/quests/today").json()["spotting_streak"]["current"] == 3
