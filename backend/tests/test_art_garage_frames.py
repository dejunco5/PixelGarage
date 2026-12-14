"""Iter36: Art Garage rebrand + avatar frames entitlement.

Verifies:
- PUT /api/profile with avatar_frame user has NOT earned -> 400
- PUT /api/profile with earned frame (admin -> all allowed) -> 200 + persisted
- GET /api/profile returns public user (including avatar_frame field via user object)
- GET /api/users/{id}/public returns avatar_frame
- Clearing frame (empty string) -> stored as None
"""
import os
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")

MEMBER = {"email": "mobiletester@example.com", "password": "Mobile1234!"}
ADMIN = {"email": "mobileadmin@example.com", "password": "Admin1234!"}


def _login(creds):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    # web uses HttpOnly cookie; csrf token must be echoed for state-changing requests
    body = r.json()
    csrf = body.get("csrf_token") or s.cookies.get("csrf_token")
    if csrf:
        s.headers["X-CSRF-Token"] = csrf
    return s, body


@pytest.fixture(scope="module")
def admin_session():
    s, _ = _login(ADMIN)
    yield s


@pytest.fixture(scope="module")
def member_session():
    s, _ = _login(MEMBER)
    yield s


@pytest.fixture(scope="module", autouse=True)
def cleanup_frames():
    """Reset any frame changes we make back to None at the end of the module."""
    yield
    for creds in (ADMIN, MEMBER):
        try:
            s, _ = _login(creds)
            s.put(f"{BASE_URL}/api/profile", json={"avatar_frame": ""}, timeout=20)
        except Exception:
            pass


class TestFrameEntitlement:
    def test_member_cannot_equip_owner_frame(self, member_session):
        r = member_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "owner"}, timeout=20
        )
        assert r.status_code == 400, r.text
        assert "unlock" in str(r.json().get("detail", "")).lower() or "haven" in str(r.json().get("detail", "")).lower()

    def test_member_cannot_equip_admin_frame(self, member_session):
        r = member_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "admin"}, timeout=20
        )
        assert r.status_code == 400

    def test_member_cannot_equip_supporter_frame(self, member_session):
        r = member_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "supporter"}, timeout=20
        )
        assert r.status_code == 400

    def test_member_cannot_equip_unlock_frame_without_badge(self, member_session):
        # Plain member does not have 'prism' in unlocked_avatars
        r = member_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "prism"}, timeout=20
        )
        assert r.status_code == 400

    def test_member_unknown_frame_rejected(self, member_session):
        r = member_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "gibberish"}, timeout=20
        )
        assert r.status_code == 400


class TestFramePersistenceAdmin:
    """Admin gets ALL frames (_frame_allowed short-circuits on user_is_admin)."""

    def test_admin_can_equip_owner_frame_and_persist(self, admin_session):
        r = admin_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "owner"}, timeout=20
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("avatar_frame") == "owner", body

        # GET /profile should reflect it on user object
        g = admin_session.get(f"{BASE_URL}/api/profile", timeout=20)
        assert g.status_code == 200
        user = g.json().get("user", {})
        assert user.get("avatar_frame") == "owner", user

    def test_admin_can_equip_prism_unlock_frame(self, admin_session):
        r = admin_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": "prism"}, timeout=20
        )
        assert r.status_code == 200, r.text
        assert r.json().get("avatar_frame") == "prism"

    def test_public_profile_returns_avatar_frame(self, admin_session):
        # First set a known frame
        admin_session.put(f"{BASE_URL}/api/profile", json={"avatar_frame": "supporter"}, timeout=20)
        prof = admin_session.get(f"{BASE_URL}/api/profile", timeout=20).json()
        uid = prof["user"]["user_id"]
        pub = admin_session.get(f"{BASE_URL}/api/users/{uid}/public", timeout=20)
        assert pub.status_code == 200, pub.text
        pub_body = pub.json()
        assert pub_body.get("avatar_frame") == "supporter", pub_body

    def test_admin_can_clear_frame(self, admin_session):
        r = admin_session.put(
            f"{BASE_URL}/api/profile", json={"avatar_frame": ""}, timeout=20
        )
        assert r.status_code == 200, r.text
        # None / empty stored
        assert not r.json().get("avatar_frame")


class TestRebrandAssertions:
    """The rebrand assertions (ART GARAGE / AG-prefix license) are rendered
    purely by the web client (LicenseCard.jsx). Backend returns raw user_id
    which the client formats. We just sanity-check /profile returns user_id
    the client can format."""

    def test_profile_returns_user_id(self, member_session):
        r = member_session.get(f"{BASE_URL}/api/profile", timeout=20)
        assert r.status_code == 200
        user = r.json().get("user", {})
        assert isinstance(user.get("user_id"), str) and user["user_id"]

    def test_public_profile_shape(self, member_session):
        r = member_session.get(f"{BASE_URL}/api/profile", timeout=20)
        uid = r.json()["user"]["user_id"]
        pub = member_session.get(f"{BASE_URL}/api/users/{uid}/public", timeout=20)
        assert pub.status_code == 200
        body = pub.json()
        # Public profile returns rarest_vehicle (still present per rebrand spec)
        assert "rarest_vehicle" in body
        # avatar_frame field is present (may be None)
        assert "avatar_frame" in body
