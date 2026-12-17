"""Small batch 4: a route stores its start point's place name once at save (same lookup as vehicles).
The isolated test server stubs the lookup (scripts/backend_test_server.py): lat/lng 0,0 = failed lookup."""
import time

from test_phase12 import API, _users, _run, _cleanup_user


def test_route_place_name_stored_at_save():
    emails, (s, other) = _users(2)
    try:
        def save(lat, lng, **extra):
            r = s.post(f"{API}/routes", json={"name": "Place check", "source": "manual", "visibility": "public",
                                             "points": [{"lat": lat, "lng": lng}, {"lat": lat + 0.01, "lng": lng + 0.01}], **extra})
            assert r.status_code == 200, r.text
            for _ in range(40):  # place name is filled in the background since Phase 19
                got = s.get(f"{API}/routes/{r.json()['id']}").json()
                if got.get("place_name") or not got.get("place_pending"):
                    return got
                time.sleep(0.25)
            return got

        ok = save(37.7793, -122.4192)
        assert ok["place_name"] == "Testville 37.78, TS"  # looked up from the start point
        assert save(0.0, 0.0)["place_name"] is None  # lookup failed: saved normally, no place
        # Stored on the route: lists and the info page read it, no lookup needed.
        assert s.get(f"{API}/routes/{ok['id']}").json()["place_name"] == "Testville 37.78, TS"
        assert {r["id"]: r for r in s.get(f"{API}/routes").json()}[ok["id"]]["place_name"] == "Testville 37.78, TS"
        # A private route shows its place only where the route itself is visible (link viewers / owner).
        priv = save(37.7793, -122.4192, visibility="private")
        assert other.get(f"{API}/routes/{priv['id']}").json()["place_name"] == "Testville 37.78, TS"
        assert priv["id"] not in [r["id"] for r in other.get(f"{API}/routes/feed", params={"q": "Place check"}).json()]
    finally:
        for e in emails:
            _run(_cleanup_user(e))
