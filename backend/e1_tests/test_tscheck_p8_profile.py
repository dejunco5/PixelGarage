from conftest import tsuser, mdb
from p8_helpers import plant, set_tz

def test_profile_current_and_best():
    c = tsuser(); set_tz(c, "UTC", quest_streak_best=5)
    plant(c, "p8prof", "UTC", [0, 1] + [5, 6, 7, 8, 9])
    st = c.get("/profile").json()["stats"]
    assert (st["spotting_streak"], st["spotting_streak_best"], st["quest_streak_best"]) == (2, 5, 5), st
