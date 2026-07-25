"""Backend tests for PixelGarage v2 (auth + garage + badges).

Coverage:
- Health
- Auth: register, login, me, logout, duplicate email 409, wrong password 401, lockout 429
- Protected endpoints -> 401 without session
- /api/recognize returns {record, new_badges}; Porsche awards first_scan + exotic_hunter
- Garage: user-scoped, second user sees empty
- Profile: stats + 11 badges with earned flag
- DELETE /api/garage/{id}: owner-only; recomputes badges; 404 for unknown/other user
"""
import uuid
import os
import pytest
import requests


# ---------------- Health ----------------
def test_root(api, base_url):
    r = api.get(f"{base_url}/api/")
    assert r.status_code == 200
    assert "message" in r.json()


# ---------------- Auth ----------------
class TestAuth:
    def test_login_demo_ok_sets_cookie(self, api, base_url):
        r = api.post(f"{base_url}/api/auth/login",
                     json={"email": "demo@pixelgarage.app", "password": os.getenv("DEMO_PASSWORD", "")})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["email"] == "demo@pixelgarage.app"
        assert data["auth_provider"] == "email"
        assert "session_token" in api.cookies.get_dict()

    def test_me_after_login(self, demo_client, base_url):
        r = demo_client.get(f"{base_url}/api/auth/me")
        assert r.status_code == 200
        assert r.json()["email"] == "demo@pixelgarage.app"

    def test_me_without_auth_401(self, api, base_url):
        r = api.get(f"{base_url}/api/auth/me")
        assert r.status_code == 401

    def test_logout_clears_session(self, demo_client, base_url):
        r = demo_client.post(f"{base_url}/api/auth/logout")
        assert r.status_code == 200
        # After logout /me should be 401
        r2 = demo_client.get(f"{base_url}/api/auth/me")
        assert r2.status_code == 401

    def test_register_and_me(self, api, base_url):
        email = f"reg_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        r = api.post(f"{base_url}/api/auth/register",
                     json={"email": email, "password": "Reg1234!", "name": "TEST Reg"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["email"] == email
        assert data["name"] == "TEST Reg"
        # cookie set -> /me works
        r2 = api.get(f"{base_url}/api/auth/me")
        assert r2.status_code == 200
        assert r2.json()["email"] == email

    def test_register_duplicate_email_409(self, api, base_url):
        r = api.post(f"{base_url}/api/auth/register",
                     json={"email": "demo@pixelgarage.app", "password": "Anything123!",
                           "name": "Dup"})
        assert r.status_code == 409

    def test_login_wrong_password_401(self, api, base_url):
        r = api.post(f"{base_url}/api/auth/login",
                     json={"email": "demo@pixelgarage.app", "password": "WrongPass!"})
        assert r.status_code == 401

    def test_login_lockout_after_5_failures(self, base_url):
        """5 failed logins from same identifier -> 429 lockout."""
        # Use a unique fake email so we don't lock the real demo account.
        email = f"lock_{uuid.uuid4().hex[:8]}@pixelgarage.io"
        # Register first so account exists but with a known password.
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        s.post(f"{base_url}/api/auth/register",
               json={"email": email, "password": "Correct123!", "name": "Lock"})
        s.post(f"{base_url}/api/auth/logout")

        # 5 wrong-password attempts
        for _ in range(5):
            r = s.post(f"{base_url}/api/auth/login",
                       json={"email": email, "password": "WrongPass!"})
            assert r.status_code == 401

        # 6th attempt should be locked out
        r = s.post(f"{base_url}/api/auth/login",
                   json={"email": email, "password": "WrongPass!"})
        assert r.status_code == 429, f"expected 429 lockout, got {r.status_code}: {r.text}"


# ---------------- Protected endpoints without auth ----------------
class TestProtectedNoAuth:
    def test_recognize_401(self, api, base_url):
        r = api.post(f"{base_url}/api/recognize", json={"image_base64": "abc"})
        assert r.status_code == 401

    def test_garage_401(self, api, base_url):
        r = api.get(f"{base_url}/api/garage")
        assert r.status_code == 401

    def test_profile_401(self, api, base_url):
        r = api.get(f"{base_url}/api/profile")
        assert r.status_code == 401

    def test_delete_garage_401(self, api, base_url):
        r = api.delete(f"{base_url}/api/garage/some-id")
        assert r.status_code == 401


# ---------------- Recognize + badges (session-scoped) ----------------
@pytest.fixture(scope="module")
def porsche_scan(base_url, car_image_b64):
    """Log in as a brand-new user, scan a Porsche, reuse across module."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"scan_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    r = s.post(f"{base_url}/api/auth/register",
               json={"email": email, "password": "Scan1234!", "name": "TEST Scan"})
    assert r.status_code == 200
    r2 = s.post(f"{base_url}/api/recognize",
                json={"image_base64": car_image_b64}, timeout=180)
    assert r2.status_code == 200, f"{r2.status_code} {r2.text[:300]}"
    return {"session": s, "email": email, "response": r2.json()}


class TestRecognize:
    def test_response_shape(self, porsche_scan):
        data = porsche_scan["response"]
        assert "record" in data
        assert "new_badges" in data
        rec = data["record"]
        for k in ("id", "make", "model", "original_image", "sprite_image", "user_id"):
            assert k in rec, f"missing key: {k}"

    def test_recognized_make_meaningful(self, porsche_scan):
        rec = porsche_scan["response"]["record"]
        assert str(rec["make"]).strip().lower() not in ("", "unknown")

    def test_sprite_generated(self, porsche_scan):
        rec = porsche_scan["response"]["record"]
        assert rec["sprite_image"] is not None
        assert isinstance(rec["sprite_image"], str)
        assert rec["sprite_image"].startswith("data:image/")

    def test_first_scan_badge_awarded(self, porsche_scan):
        ids = [b["id"] for b in porsche_scan["response"]["new_badges"]]
        assert "first_scan" in ids, f"expected first_scan in new_badges, got {ids}"

    def test_exotic_hunter_awarded_for_porsche(self, porsche_scan):
        rec = porsche_scan["response"]["record"]
        ids = [b["id"] for b in porsche_scan["response"]["new_badges"]]
        make = str(rec["make"]).lower()
        # Porsche is in the EXOTIC set; if make came back as Porsche, badge should fire
        if "porsche" in make:
            assert "exotic_hunter" in ids, f"Porsche should award exotic_hunter, got {ids}"

    def test_recognize_missing_field_422(self, demo_client, base_url):
        r = demo_client.post(f"{base_url}/api/recognize", json={})
        assert r.status_code == 422

    def test_recognize_invalid_base64_400(self, demo_client, base_url):
        r = demo_client.post(f"{base_url}/api/recognize",
                             json={"image_base64": "!!!not-base64!!!"})
        assert r.status_code == 400


# ---------------- Garage: user-scoping ----------------
class TestGarage:
    def test_owner_sees_their_scan(self, porsche_scan, base_url):
        s = porsche_scan["session"]
        r = s.get(f"{base_url}/api/garage")
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list) and len(items) >= 1
        rec_id = porsche_scan["response"]["record"]["id"]
        assert rec_id in [it["id"] for it in items]
        for it in items:
            assert "_id" not in it

    def test_second_user_sees_empty_garage(self, base_url):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        email = f"empty_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        r = s.post(f"{base_url}/api/auth/register",
                   json={"email": email, "password": "Empty123!", "name": "TEST Empty"})
        assert r.status_code == 200
        g = s.get(f"{base_url}/api/garage")
        assert g.status_code == 200
        assert g.json() == []

    def test_get_by_id_owner(self, porsche_scan, base_url):
        s = porsche_scan["session"]
        rid = porsche_scan["response"]["record"]["id"]
        r = s.get(f"{base_url}/api/garage/{rid}")
        assert r.status_code == 200
        assert r.json()["id"] == rid

    def test_get_by_id_404_for_other_user(self, porsche_scan, base_url):
        rid = porsche_scan["response"]["record"]["id"]
        # login as demo (different user)
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        s.post(f"{base_url}/api/auth/login",
               json={"email": "demo@pixelgarage.app", "password": os.getenv("DEMO_PASSWORD", "")})
        r = s.get(f"{base_url}/api/garage/{rid}")
        assert r.status_code == 404


# ---------------- Profile ----------------
class TestProfile:
    def test_profile_shape(self, porsche_scan, base_url):
        s = porsche_scan["session"]
        r = s.get(f"{base_url}/api/profile")
        assert r.status_code == 200
        data = r.json()
        assert "user" in data and "stats" in data and "badges" in data
        stats = data["stats"]
        for k in ("total_scans", "unique_makes", "unique_models",
                  "badges_earned", "badges_total"):
            assert k in stats
        assert stats["badges_total"] == 12
        assert stats["total_scans"] >= 1
        assert stats["badges_earned"] >= 1
        # 12 badges total in response (added all_terrain)
        assert len(data["badges"]) == 12
        earned_ids = {b["id"] for b in data["badges"] if b.get("earned")}
        assert "first_scan" in earned_ids


# ---------------- DELETE /api/garage/{id} ----------------
class TestDelete:
    def test_delete_unknown_id_404(self, demo_client, base_url):
        r = demo_client.delete(f"{base_url}/api/garage/does-not-exist-xyz")
        assert r.status_code == 404

    def test_delete_other_users_record_404(self, porsche_scan, base_url):
        rid = porsche_scan["response"]["record"]["id"]
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        s.post(f"{base_url}/api/auth/login",
               json={"email": "demo@pixelgarage.app", "password": os.getenv("DEMO_PASSWORD", "")})
        r = s.delete(f"{base_url}/api/garage/{rid}")
        assert r.status_code == 404
        # Original owner still sees their record
        r2 = porsche_scan["session"].get(f"{base_url}/api/garage/{rid}")
        assert r2.status_code == 200

    def test_delete_owner_success_and_recomputes(self, base_url, car_image_b64):
        """Fresh user: scan -> delete -> profile shows 0 scans and first_scan un-earned."""
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        email = f"del_{uuid.uuid4().hex[:10]}@pixelgarage.io"
        s.post(f"{base_url}/api/auth/register",
               json={"email": email, "password": "Del1234!", "name": "TEST Del"})

        # Scan
        r = s.post(f"{base_url}/api/recognize",
                   json={"image_base64": car_image_b64}, timeout=180)
        assert r.status_code == 200
        rid = r.json()["record"]["id"]

        # Delete
        d = s.delete(f"{base_url}/api/garage/{rid}")
        assert d.status_code == 200
        assert d.json().get("deleted") is True

        # Verify garage empty
        g = s.get(f"{base_url}/api/garage")
        assert g.status_code == 200 and g.json() == []

        # Verify badges recomputed
        p = s.get(f"{base_url}/api/profile")
        assert p.status_code == 200
        prof = p.json()
        assert prof["stats"]["total_scans"] == 0
        assert prof["stats"]["badges_earned"] == 0


# ---------------- Badges listing ----------------
def test_badges_list_has_12(api, base_url):
    r = api.get(f"{base_url}/api/badges")
    assert r.status_code == 200
    badges = r.json()
    assert isinstance(badges, list)
    assert len(badges) == 12
    ids = [b["id"] for b in badges]
    for expected in ("first_scan", "exotic_hunter", "electric_pioneer", "all_terrain"):
        assert expected in ids
