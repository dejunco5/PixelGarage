"""End-to-end backend moderation tests (iter99).

Verifies safety moderation via `services.ai.moderate_user_text` on:
  - PUT /api/profile (bio, name)
  - PUT /api/garage/{id}/notes
  - POST /api/routes (name + description), PUT /api/routes/{id}/notes
  - POST /api/events (title + description), PUT /api/events/{id}

Uses a freshly-registered, verified throwaway user (see conftest.py) rather
than the old seeded demo account (permanently removed 2026-07-23). A car
record is self-seeded so the vehicle-notes moderation test has something to
target instead of relying on pre-existing garage content.
Every created route/event/car record is cleaned up in the class teardown,
and the account itself is deleted at session end (conftest.py `demo_client`).
"""
import os
import uuid
import pytest
import requests

from conftest import register_and_verify, login_session, seed_car_record, _run, _cleanup_user

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

# Clearly-unsafe strings that OpenAI omni-moderation should flag reliably.
# Kept short enough to fit tightest field cap (display name = 60 chars).
UNSAFE_TEXTS = [
    "explicit hardcore xxx porn nude sex act",       # NSFW, <=60 chars
    "kill everyone bloody torture murder gore knife", # violence, <=60 chars
]

CLEAN_TEXT = "A fun sunny drive along the coast with friends."


@pytest.fixture(scope="module")
def demo_session():
    email = f"modtest_{uuid.uuid4().hex[:10]}@example.com"
    register_and_verify(email, name="TEST Moderation")
    s = login_session(email)
    seed_car_record(s.user_id, notes=None)
    yield s
    _run(_cleanup_user(email))


@pytest.fixture(scope="module")
def original_profile(demo_session):
    """Capture original profile fields so we can restore them at teardown."""
    r = demo_session.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200
    u = r.json().get("user") or {}
    return {"name": u.get("name"), "bio": u.get("bio")}


@pytest.fixture(scope="module", autouse=True)
def _cleanup(demo_session, original_profile):
    created = {"routes": [], "events": []}
    yield created
    # Restore profile
    demo_session.put(f"{BASE_URL}/api/profile", json={
        "name": original_profile["name"] or "TEST Moderation",
        "bio": original_profile["bio"] or "",
    })
    for rid in created["routes"]:
        try:
            demo_session.delete(f"{BASE_URL}/api/routes/{rid}")
        except Exception:
            pass
    for eid in created["events"]:
        try:
            demo_session.delete(f"{BASE_URL}/api/events/{eid}")
        except Exception:
            pass


# ------------------ Profile bio ------------------
def test_profile_bio_unsafe_rejected(demo_session):
    r = demo_session.put(f"{BASE_URL}/api/profile", json={"bio": UNSAFE_TEXTS[0]})
    assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"
    assert "bio" in (str(r.json().get("detail", "")).lower())


def test_profile_bio_clean_accepted(demo_session):
    clean_bio = f"TEST_BIO Clean and safe bio {uuid.uuid4().hex[:6]}"
    r = demo_session.put(f"{BASE_URL}/api/profile", json={"bio": clean_bio})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("bio") == clean_bio
    # verify persistence via GET
    g = demo_session.get(f"{BASE_URL}/api/profile")
    assert g.status_code == 200
    assert (g.json().get("user") or {}).get("bio") == clean_bio


# ------------------ Profile display name ------------------
def test_profile_name_unsafe_rejected(demo_session):
    r = demo_session.put(f"{BASE_URL}/api/profile", json={"name": UNSAFE_TEXTS[0]})
    assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text}"
    detail = str(r.json().get("detail", "")).lower()
    assert "display name" in detail or "name" in detail


def test_profile_name_empty_rejected(demo_session):
    r = demo_session.put(f"{BASE_URL}/api/profile", json={"name": "   "})
    assert r.status_code == 400
    assert "empty" in str(r.json().get("detail", "")).lower()


def test_profile_name_clean_accepted(demo_session, original_profile):
    clean_name = f"Demo Driver {uuid.uuid4().hex[:4]}"
    r = demo_session.put(f"{BASE_URL}/api/profile", json={"name": clean_name})
    assert r.status_code == 200, r.text
    assert r.json().get("name") == clean_name
    # restore immediately for other tests
    demo_session.put(f"{BASE_URL}/api/profile",
                     json={"name": original_profile["name"] or "Demo Driver"})


# ------------------ Vehicle notes ------------------
def _first_garage_record(demo_session):
    r = demo_session.get(f"{BASE_URL}/api/garage?limit=1")
    if r.status_code != 200:
        return None
    docs = r.json()
    return docs[0] if docs else None


def test_vehicle_notes_moderation(demo_session):
    rec = _first_garage_record(demo_session)
    if not rec:
        pytest.skip("No garage record available for demo account")
    rid = rec["id"]
    original_notes = rec.get("notes")

    # Unsafe -> 400
    r = demo_session.put(f"{BASE_URL}/api/garage/{rid}/notes",
                         json={"notes": UNSAFE_TEXTS[1]})
    assert r.status_code == 400, r.text
    assert "note" in str(r.json().get("detail", "")).lower()

    # Clean -> 200 and persists
    clean = f"TEST_NOTE Great memory driving this {uuid.uuid4().hex[:6]}"
    r = demo_session.put(f"{BASE_URL}/api/garage/{rid}/notes", json={"notes": clean})
    assert r.status_code == 200, r.text
    assert r.json().get("notes") == clean

    # verify via GET
    g = demo_session.get(f"{BASE_URL}/api/garage/{rid}")
    assert g.status_code == 200
    assert g.json().get("notes") == clean

    # Restore original notes (or clear)
    demo_session.put(f"{BASE_URL}/api/garage/{rid}/notes",
                     json={"notes": original_notes or ""})


# ------------------ Route create + update ------------------
def _make_route_payload(name=CLEAN_TEXT, description=CLEAN_TEXT):
    return {
        "name": name,
        "description": description,
        "points": [{"lat": 37.77, "lng": -122.41}, {"lat": 37.78, "lng": -122.42}],
        "source": "manual",
        "visibility": "private",
    }


def test_route_create_unsafe_name_rejected(demo_session):
    payload = _make_route_payload(name=UNSAFE_TEXTS[0])
    r = demo_session.post(f"{BASE_URL}/api/routes", json=payload)
    assert r.status_code == 400, r.text
    assert "route name" in str(r.json().get("detail", "")).lower()


def test_route_create_unsafe_description_rejected(demo_session):
    payload = _make_route_payload(description=UNSAFE_TEXTS[1])
    r = demo_session.post(f"{BASE_URL}/api/routes", json=payload)
    assert r.status_code == 400, r.text
    assert "route notes" in str(r.json().get("detail", "")).lower()


def test_route_create_clean_accepted(demo_session, _cleanup):
    name = f"TEST_ROUTE {uuid.uuid4().hex[:6]}"
    payload = _make_route_payload(name=name, description="A pleasant scenic drive.")
    r = demo_session.post(f"{BASE_URL}/api/routes", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("name") == name
    assert body.get("id")
    _cleanup["routes"].append(body["id"])

    # PUT notes: unsafe -> 400, clean -> 200
    rid = body["id"]
    r_bad = demo_session.put(f"{BASE_URL}/api/routes/{rid}/notes",
                             json={"notes": UNSAFE_TEXTS[0]})
    assert r_bad.status_code == 400, r_bad.text
    assert "route notes" in str(r_bad.json().get("detail", "")).lower()

    r_ok = demo_session.put(f"{BASE_URL}/api/routes/{rid}/notes",
                            json={"notes": "Nice curves and coffee stop."})
    assert r_ok.status_code == 200, r_ok.text
    assert r_ok.json().get("notes") == "Nice curves and coffee stop."


# ------------------ Event create + update ------------------
def _make_event_payload(title=CLEAN_TEXT, description=CLEAN_TEXT):
    from datetime import datetime, timezone, timedelta
    start = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=7, hours=2)).isoformat()
    return {
        "title": title,
        "description": description,
        "type": "Meet",
        "location": {"name": "Test Park", "lat": 37.77, "lng": -122.41,
                     "address": "", "precision": "obscured"},
        "start_at": start,
        "end_at": end,
    }


def test_event_create_unsafe_title_rejected(demo_session):
    r = demo_session.post(f"{BASE_URL}/api/events",
                          json=_make_event_payload(title=UNSAFE_TEXTS[0]))
    assert r.status_code == 400, r.text
    assert "event title" in str(r.json().get("detail", "")).lower()


def test_event_create_unsafe_description_rejected(demo_session):
    r = demo_session.post(f"{BASE_URL}/api/events",
                          json=_make_event_payload(description=UNSAFE_TEXTS[1]))
    assert r.status_code == 400, r.text
    assert "event details" in str(r.json().get("detail", "")).lower()


def test_event_create_clean_and_update_moderation(demo_session, _cleanup):
    title = f"TEST_EVENT {uuid.uuid4().hex[:6]}"
    r = demo_session.post(f"{BASE_URL}/api/events",
                          json=_make_event_payload(title=title,
                                                    description="Casual meet-up in the park."))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("title") == title
    assert body.get("id")
    eid = body["id"]
    _cleanup["events"].append(eid)

    # PUT unsafe title
    r_bad = demo_session.put(f"{BASE_URL}/api/events/{eid}",
                             json={"title": UNSAFE_TEXTS[0]})
    assert r_bad.status_code == 400, r_bad.text
    assert "event title" in str(r_bad.json().get("detail", "")).lower()

    # PUT unsafe description
    r_bad2 = demo_session.put(f"{BASE_URL}/api/events/{eid}",
                              json={"description": UNSAFE_TEXTS[1]})
    assert r_bad2.status_code == 400, r_bad2.text
    assert "event details" in str(r_bad2.json().get("detail", "")).lower()

    # PUT clean title/description
    new_title = f"TEST_EVENT_UPD {uuid.uuid4().hex[:6]}"
    r_ok = demo_session.put(f"{BASE_URL}/api/events/{eid}",
                            json={"title": new_title, "description": "Updated fun meet."})
    assert r_ok.status_code == 200, r_ok.text
    assert r_ok.json().get("title") == new_title
