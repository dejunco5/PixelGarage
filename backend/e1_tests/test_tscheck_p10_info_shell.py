"""Phase 10: data behind the info shell (route/event detail, ICS, interested, auth gates)."""
import httpx

B = "http://localhost:8001/api"
ROUTE = "e3cc95e6-5379-437b-a1bf-49bde2d90652"  # tscheck-p10-route (created by this iteration)
EVT = "evt_1075c010127b"  # tscheck-p10-event (created by this iteration)


def login(email):
    c = httpx.Client(base_url=B, timeout=20)
    c.get("/auth/session")
    r = c.post("/auth/login", json={"email": email, "password": "Velvet-Piston-48z"},
               headers={"X-CSRF-Token": c.cookies.get("csrf_token", "")})
    assert r.status_code == 200, r.text[:200]
    tok = r.headers.get("x-csrf-token") or [x.value for x in c.cookies.jar if x.name == "csrf_token"][-1]
    c.headers["X-CSRF-Token"] = tok
    # cookies are Secure; send them explicitly over plain-http localhost
    c.headers["Cookie"] = "; ".join(f"{x.name}={x.value}" for x in c.cookies.jar)
    c.cookies.clear()
    return c


def test_route_and_event_detail_and_ics():
    c = login("admin.test@example.com")
    r = c.get(f"/routes/{ROUTE}")
    assert r.status_code == 200 and r.json()["vehicle"]["id"] == "tscheck-p10-veh"
    e = c.get(f"/events/{EVT}")
    assert e.status_code == 200 and e.json()["title"].startswith("tscheck-p10-event")
    ics = c.get(f"/events/{EVT}/ics")
    assert ics.status_code == 200 and "BEGIN:VCALENDAR" in ics.text


def test_interested_toggle_and_auth_gate():
    c = login("admin.test@example.com")
    r1 = c.post(f"/events/{EVT}/interested")
    assert r1.status_code == 200, r1.text[:200]
    r2 = c.post(f"/events/{EVT}/interested")
    assert r2.status_code == 200
    anon = httpx.post(f"{B}/events/{EVT}/interested", timeout=20)
    assert anon.status_code in (401, 403)
