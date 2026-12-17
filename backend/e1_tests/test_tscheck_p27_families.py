from conftest import tsuser
from p25_helpers import mk_landmark
from p27_helpers import seed_ci, badges

CATS = ("race_tracks", "roads_passes", "car_culture", "garages", "transport_museums", "airports",
        "marinas_harbours", "heritage_rail", "space", "cycling", "offroad")
CONTS = [("France", "Europe"), ("Kenya", "Africa"), ("Japan", "Asia"), ("USA", "North America"),
         ("Brazil", "South America"), ("Australia", "Oceania")]

def _trigger(c):
    lid = mk_landmark("p27trig")
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.0751, "lng": -1.0167, "accuracy": 10})
    assert r.status_code == 200, r.text
    return {x["id"] if isinstance(x, dict) else x for x in r.json()["new_badges"]}

def test_border_hopper_three_countries():
    c = tsuser()
    seed_ci(c.user_id, "tscheck-x1", country="France"); seed_ci(c.user_id, "tscheck-x2", country="Germany")
    new = _trigger(c)  # UK = 3rd country
    assert "lm_countries_3" in new; bm, _ = badges(c); assert bm["lm_countries_3"]["name"] == "Border Hopper" and bm["lm_countries_3"]["earned"]
    assert "lm_continents_6" not in new

def test_six_continents():
    c = tsuser()
    for i, (co, ct) in enumerate(CONTS[1:]): seed_ci(c.user_id, f"tscheck-c{i}", country=co, continent=ct)
    new = _trigger(c)
    assert "lm_continents_6" in new; bm, _ = badges(c); assert bm["lm_continents_6"]["name"] == "Six Continents"

def test_grand_tour_all_categories():
    c = tsuser()
    for i, cat in enumerate(CATS[1:]): seed_ci(c.user_id, f"tscheck-g{i}", category=cat)
    new = _trigger(c)
    assert "lm_grand_tour" in new; bm, _ = badges(c)
    assert bm["lm_grand_tour"]["name"] == "Grand Tour" and bm["lm_grand_tour"]["progress"] == {"current": 11, "target": 11}
