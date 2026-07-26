"""Backend tests for Admin System panel + email outbox + CDN share images."""
import os
import re
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://garage-demo.preview.emergentagent.com").rstrip("/")
ADMIN_EMAIL = "qa_sys_panel@resend.dev"
ADMIN_PASSWORD = "Zephyr7!Bolt9"
SHARE_ID = "qguX8b1fu70"


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
               timeout=15)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text[:300]}"
    # CSRF cookie
    csrf = s.cookies.get("csrf_token") or s.cookies.get("csrftoken") or s.cookies.get("XSRF-TOKEN")
    if csrf:
        s.headers.update({"X-CSRF-Token": csrf, "X-CSRFToken": csrf, "X-XSRF-TOKEN": csrf})
    return s


@pytest.fixture(scope="module")
def anon_session():
    return requests.Session()


class TestAdminProtection:
    def test_system_health_unauth(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/admin/system-health", timeout=10)
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"

    def test_email_outbox_unauth(self, anon_session):
        r = anon_session.get(f"{BASE_URL}/api/admin/email-outbox", timeout=10)
        assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"


class TestAdminEndpoints:
    def test_system_health(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/system-health", timeout=15)
        assert r.status_code == 200, r.text[:400]
        data = r.json()
        assert isinstance(data, dict)
        print("system-health keys:", list(data.keys()))
        print("system-health payload sample:", str(data)[:600])

    def test_email_outbox_list(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/email-outbox", timeout=15)
        assert r.status_code == 200, r.text[:400]
        data = r.json()
        # Accept list or dict wrapping list
        items = data if isinstance(data, list) else data.get("items") or data.get("emails") or []
        print("email-outbox count:", len(items))
        # Look for the seeded failed doc
        subjects = [str(i.get("subject", "")) for i in items]
        assert any("QA seeded failed email" in s for s in subjects), \
            f"seeded 'QA seeded failed email' not found. subjects sample: {subjects[:10]}"

    def test_email_outbox_retry_single(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/email-outbox", timeout=15)
        items = r.json() if isinstance(r.json(), list) else (r.json().get("items") or r.json().get("emails") or [])
        failed = [i for i in items if str(i.get("status", "")).lower() == "failed"]
        if not failed:
            pytest.skip("no failed emails available to retry (may have been requeued already)")
        target = failed[0]
        eid = target.get("id") or target.get("_id") or target.get("email_id")
        assert eid, f"no id field in outbox item: {target}"
        r2 = admin_session.post(f"{BASE_URL}/api/admin/email-outbox/retry",
                                json={"id": eid}, timeout=15)
        assert r2.status_code in (200, 202), f"retry failed {r2.status_code} {r2.text[:300]}"
        print("retry response:", r2.json())


class TestShareCDN:
    def test_polaroid_redirects_to_media(self):
        r = requests.get(f"{BASE_URL}/api/s/{SHARE_ID}/polaroid.png",
                         allow_redirects=False, timeout=20)
        # Accept 302 redirect OR 200 inline fallback (spec says redirect preferred)
        print("polaroid status:", r.status_code, "Location:", r.headers.get("Location"))
        assert r.status_code in (200, 302, 307), f"unexpected status {r.status_code}"
        if r.status_code in (302, 307):
            loc = r.headers.get("Location", "")
            assert "/api/media/" in loc, f"Location not pointing to /api/media/: {loc}"
            # Follow redirect
            if loc.startswith("/"):
                loc = BASE_URL + loc
            r2 = requests.get(loc, timeout=20)
            assert r2.status_code == 200, f"media fetch failed {r2.status_code}"
            ctype = r2.headers.get("Content-Type", "")
            assert "image/png" in ctype, f"expected image/png, got {ctype}"
        else:
            # Fallback: inline png bytes
            ctype = r.headers.get("Content-Type", "")
            assert "image/png" in ctype, f"expected image/png, got {ctype}"
