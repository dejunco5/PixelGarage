from conftest import tsuser
from p25_helpers import mk_landmark


def test_far_checkin_refused_even_with_client_flag():
    c = tsuser()
    lid = mk_landmark("far")
    # ~5 km north
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.12, "lng": -1.016667, "accuracy": 5})
    assert r.status_code == 403 and "You need to be at tscheck far to check in" in r.text, r.text
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 40.0, "lng": 10.0, "in_range": True, "distance_m": 0})
    assert r.status_code in (403, 422), r.text
    assert c.get(f"/landmarks/{lid}").json()["checkin_count"] == 0


def test_non_primary_waypoint_accepted():
    c = tsuser()
    lid = mk_landmark("line", lat=51.0, lng=0.0, category="heritage_rail", mode="waypoints", radius=300,
                      waypoints=[[51.0, 0.0], [51.2, 0.3], [51.4, 0.6]])
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 51.4005, "lng": 0.6, "accuracy": 20})
    assert r.status_code == 200, r.text
