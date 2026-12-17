from conftest import tsuser, mdb
from p25_helpers import mk_landmark


def test_checkin_once_ever_and_no_undo():
    c = tsuser()
    lid = mk_landmark("once")
    r = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.0751, "lng": -1.0167, "accuracy": 10})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["is_checked_in"] and b["checkin_count"] == 1 and b["stamp"]["name"] == "tscheck once"
    assert any(p["user_id"] == c.user_id for p in b["checkins"])
    d = c.get(f"/landmarks/{lid}").json()
    assert d["is_checked_in"] is True and d["checkin_count"] == 1
    r2 = c.post(f"/landmarks/{lid}/checkin", json={"lat": 52.0751, "lng": -1.0167})
    assert r2.status_code == 409 and "Already in your passport" in r2.text
    # no undo endpoint
    assert c.delete(f"/landmarks/{lid}/checkin").status_code in (404, 405)
    assert mdb.landmarks.find_one({"id": lid})["checkin_count"] == 1


def test_guest_cannot_checkin():
    import httpx
    from conftest import API
    lid = mk_landmark("guest")
    assert httpx.get(f"{API}/landmarks/{lid}").status_code == 200
    r = httpx.post(f"{API}/landmarks/{lid}/checkin", json={"lat": 52.075, "lng": -1.016667})
    assert r.status_code in (401, 403), r.text
