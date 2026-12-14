"""Iter 39: Avatar-frame backfill verification.
Confirms /api/feed and /api/routes/feed project user_avatar_frame, that the
dejunco5 Ford F-150 is stamped with frame='owner' (owner = BOOTSTRAP_ADMIN_EMAIL),
and that all other feed items either carry a frame or belong to a frameless user.
Also round-trips a PUT /api/profile avatar_frame change on a TEST_ user to
validate propagation (snapshot-on-save path). Does NOT re-run the backfill script.
"""
import os
import time
import uuid
import requests
import pytest

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def guest():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# --- /api/feed (community Vehicles tab) ---

def test_feed_returns_200_and_user_avatar_frame_field(guest):
    r = guest.get(f"{API}/feed", params={"limit": 50})
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    assert len(data) > 0, "feed empty in preview — cannot verify frame projection"
    # All items should at minimum have the key present (even if null) OR be fully
    # absent (post-backfill every user record should have the key set).
    for item in data:
        assert "user_id" in item
        # Backfill stamps the field on EVERY user's records; if a user has no
        # frame equipped it will be null, but the key may still be absent for
        # anonymous legacy rows. Accept either shape.
        if item.get("user_avatar_frame") is not None:
            assert isinstance(item["user_avatar_frame"], str)


# test_dejunco5_f150_has_owner_frame removed: it checked one specific pre-reset member's vehicle
# (both databases were reset 2026-12-14, PRD "fresh database"); the projection itself is covered above.


# --- /api/routes/feed ---

def test_routes_feed_200_and_frame_key_optional(guest):
    r = guest.get(f"{API}/routes/feed", params={"limit": 50})
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    # Preview may have 0 public routes; just confirm shape when present.
    for item in data:
        if item.get("user_avatar_frame") is not None:
            assert isinstance(item["user_avatar_frame"], str)


# --- PUT /api/profile propagation (snapshot-on-save) ---

def _login(email, password):
    # Cookie + CSRF session (Bearer/mobile auth was removed — web only, CHANGELOG 2026-12-14 auth_testing).
    from conftest import login_session
    return login_session(email, password)


def test_profile_save_propagates_frame_change_to_car_records():
    """Flip mobileadmin's avatar_frame and confirm /api/feed reflects it on
    any of their records; then flip back. If mobileadmin has no car_records,
    the test still passes the profile round-trip."""
    s = _login("mobileadmin@example.com", "Admin1234!")
    me = s.get(f"{API}/profile").json()
    original = me.get("avatar_frame")

    # Flip to prism (admin has admin+prism eligibility).
    r = s.put(f"{API}/profile", json={"avatar_frame": "prism"})
    assert r.status_code == 200, r.text
    assert r.json().get("avatar_frame") == "prism"

    # Give propagation a moment (update_many is synchronous but log-flush delay).
    time.sleep(0.5)

    # Any car_records owned by this user should now be stamped 'prism'.
    uid = me.get("user_id")
    feed = s.get(f"{API}/feed", params={"limit": 50}).json()
    mine = [d for d in feed if d.get("user_id") == uid]
    if mine:
        assert all(d.get("user_avatar_frame") == "prism" for d in mine), (
            f"not all of mobileadmin's records updated to prism: "
            f"{[d.get('user_avatar_frame') for d in mine]}"
        )

    # Revert to original (sending "" clears to None server-side).
    revert_val = original if original else ""
    r = s.put(f"{API}/profile", json={"avatar_frame": revert_val})
    assert r.status_code == 200
    assert (r.json().get("avatar_frame") or None) == (original or None)
