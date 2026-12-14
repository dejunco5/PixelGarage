"""
Iteration 131 — Regression tests after MAJOR dependency security upgrades.

Scope (all against the external preview backend):
  * HIGHEST RISK: Pillow 12 -> 13 share-card / polaroid / collage / sprite PNG rendering.
  * Auth: PyJWT 2.15 cookie login, /api/auth/session, logout, CSRF double-submit.
  * DB: pymongo 4.20 reads/writes (/api/garage, /api/feed, PUT /api/settings).
  * aiohttp 3.14.5 imports cleanly (no runtime errors).
  * Admin: /api/admin/dependencies still returns a report.

Uses the seeded mobiletester + mobileadmin accounts and the member's existing
seeded vehicle. We do NOT create or delete seed records — we only mint
(idempotent) share ids and read back images.
"""
import io
import os
import struct
import zlib

import pytest
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASSWORD = "Mobile1234!"
ADMIN_EMAIL = "mobileadmin@example.com"
ADMIN_PASSWORD = "Admin1234!"

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _login(email: str, password: str):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    # cookies set
    assert "session_token" in s.cookies, "HttpOnly session_token cookie missing"
    assert "csrf_token" in s.cookies, "csrf_token cookie missing"
    s.headers["X-CSRF-Token"] = s.cookies.get("csrf_token")
    return s


def _png_dims(png_bytes: bytes):
    """Parse width/height from a PNG IHDR chunk without needing PIL."""
    assert png_bytes[:8] == PNG_SIG, "not a PNG signature"
    # IHDR is right after sig: 4 bytes length + 'IHDR' + 13 bytes data + 4 bytes crc
    length = struct.unpack(">I", png_bytes[8:12])[0]
    assert length == 13
    assert png_bytes[12:16] == b"IHDR"
    width, height = struct.unpack(">II", png_bytes[16:24])
    return width, height


# ---------------------- AUTH (PyJWT 2.15) ----------------------
class TestAuthRegression:
    def test_cookie_login_session_logout(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        sess = s.get(f"{API}/auth/session", timeout=30)
        assert sess.status_code == 200
        body = sess.json()
        # session shape varies slightly — accept either flat or wrapped
        user = body.get("user") or body
        assert (user.get("email") or body.get("email")) == MEMBER_EMAIL

        out = s.post(f"{API}/auth/logout", timeout=30)
        assert out.status_code in (200, 204)
        sess2 = s.get(f"{API}/auth/session", timeout=30)
        # After logout, must NOT be authenticated as the member.
        if sess2.status_code == 200:
            u2 = sess2.json().get("user") or sess2.json()
            assert (u2 or {}).get("email") != MEMBER_EMAIL
        else:
            assert sess2.status_code in (401, 403)

    def test_csrf_still_enforced_on_cookie_writes(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        # Strip csrf header and attempt a PUT /api/settings — must be rejected.
        headers = {k: v for k, v in s.headers.items() if k.lower() != "x-csrf-token"}
        r = requests.put(
            f"{API}/settings",
            json={"privacy": {"public_profile": True}},
            cookies=s.cookies,
            headers=headers,
            timeout=30,
        )
        assert r.status_code in (401, 403), f"CSRF not enforced: {r.status_code} {r.text[:200]}"


# ---------------------- DB (pymongo 4.20) ----------------------
class TestDbReadsAndWrites:
    def test_garage_feed_read(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        g = s.get(f"{API}/garage", timeout=30)
        assert g.status_code == 200, g.text
        gj = g.json()
        items = gj.get("items") if isinstance(gj, dict) else gj
        assert isinstance(items, list)
        assert len(items) >= 1, "member should have >=1 seeded vehicle"

        f = requests.get(f"{API}/feed?limit=5", timeout=30)
        assert f.status_code == 200, f.text

    def test_settings_put_persists(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        before = s.get(f"{API}/auth/session", timeout=30).json()
        before_user = before.get("user") or before

        # PUT /api/settings merges payload into user.preferences and the response
        # echoes the full preferences dict. Toggle notifPrefs.badges (known schema
        # field in SettingsUpdate).
        prev_prefs = dict((before_user.get("preferences") or {}))
        prev_badges = ((prev_prefs.get("notifPrefs") or {}).get("badges"))
        new_badges = not bool(prev_badges)

        r = s.put(f"{API}/settings", json={"notifPrefs": {"badges": new_badges}}, timeout=30)
        assert r.status_code == 200, f"PUT /api/settings failed: {r.status_code} {r.text}"
        body = r.json()
        got = (((body.get("preferences") or {}).get("notifPrefs")) or {}).get("badges")
        assert got == new_badges, f"pymongo 4.20 write did not persist on write-echo: {body}"

        # Round-trip via session (full read path)
        after = s.get(f"{API}/auth/session", timeout=30).json()
        after_user = after.get("user") or after
        got2 = (((after_user.get("preferences") or {}).get("notifPrefs")) or {}).get("badges")
        assert got2 == new_badges, "preferences not readable after write"

        # Restore if we actually changed anything from a previous bool
        if isinstance(prev_badges, bool):
            s.put(f"{API}/settings", json={"notifPrefs": {"badges": prev_badges}}, timeout=30)


# ---------------------- SHARE CARD (Pillow 13 — HIGHEST RISK) ----------------------
class TestShareRendering:
    def _get_first_sprite_record(self, s: requests.Session):
        g = s.get(f"{API}/garage", timeout=30).json()
        items = g.get("items") if isinstance(g, dict) else g
        for rec in items or []:
            if rec.get("sprite_image"):
                return rec
        pytest.skip("No vehicle with sprite_image available for share tests")

    def test_single_share_sprite_png_valid(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._get_first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/{rid}/share", timeout=30)
        assert r.status_code == 200, r.text
        share_id = r.json()["share_id"]
        assert share_id and isinstance(share_id, str)

        # sprite.png (may be a passthrough if sprite is already a PNG data URL, or
        # may be a JPG/WEBP from unsplash seed; API returns the original mime)
        sp = requests.get(f"{API}/s/{share_id}/sprite.png", timeout=30)
        assert sp.status_code == 200, sp.text[:200]
        assert len(sp.content) > 100
        # media_type returned by API
        assert sp.headers.get("content-type", "").startswith(("image/",)), sp.headers

    def test_single_share_polaroid_png_valid(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._get_first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/{rid}/share", timeout=30)
        assert r.status_code == 200
        share_id = r.json()["share_id"]

        # Polaroid is rendered by Pillow 13 — the top risk.
        pp = requests.get(f"{API}/s/{share_id}/polaroid.png", timeout=60)
        assert pp.status_code == 200, f"polaroid render failed: {pp.status_code} {pp.text[:400]}"
        assert pp.content[:8] == PNG_SIG, "polaroid is not a valid PNG"
        w, h = _png_dims(pp.content)
        # share.py pins POLA_W, POLA_H = 1140, 1420
        assert (w, h) == (1140, 1420), f"unexpected polaroid dims: {w}x{h}"
        assert len(pp.content) > 5_000, "polaroid PNG suspiciously small"

    def test_share_html_crawler_page_200(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._get_first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/{rid}/share", timeout=30)
        share_id = r.json()["share_id"]

        html = requests.get(f"{API}/s/{share_id}", timeout=30, allow_redirects=False)
        assert html.status_code == 200, html.status_code
        assert "text/html" in html.headers.get("content-type", "")
        body = html.text.lower()
        assert "og:image" in body or "twitter:image" in body

    def test_garage_collage_png_valid(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._get_first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")

        r = s.post(f"{API}/garage/share-collage", json={"record_ids": [rid]}, timeout=30)
        assert r.status_code == 200, f"collage create failed: {r.status_code} {r.text}"
        share_id = r.json()["share_id"]
        assert share_id

        # Collage PNG rendered by Pillow 13
        cg = requests.get(f"{API}/gs/{share_id}/collage.png", timeout=90)
        assert cg.status_code == 200, f"collage render failed: {cg.status_code} {cg.text[:400]}"
        assert cg.content[:8] == PNG_SIG, "collage is not a valid PNG"
        w, h = _png_dims(cg.content)
        assert w >= 400 and h >= 400, f"collage dims too small: {w}x{h}"
        assert len(cg.content) > 5_000

        html = requests.get(f"{API}/gs/{share_id}", timeout=30, allow_redirects=False)
        assert html.status_code == 200
        assert "text/html" in html.headers.get("content-type", "")


# ---------------------- AIOHTTP import sanity ----------------------
class TestAiohttpSanity:
    def test_backend_startup_no_import_errors(self):
        """If aiohttp/yarl/multidict upgrade broke an import, /api/health 500s."""
        r = requests.get(f"{API}/health", timeout=30)
        # Some apps use /api or /api/healthz — accept either success or 404,
        # but NEVER a 5xx from an import failure.
        assert r.status_code < 500, f"backend 5xx on health: {r.status_code} {r.text[:200]}"


# ---------------------- ADMIN dependency report ----------------------
class TestAdminDependenciesReport:
    def test_admin_dependencies_returns_report(self):
        s = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        r = s.get(f"{API}/admin/dependencies", timeout=60)
        assert r.status_code == 200, f"/api/admin/dependencies failed: {r.status_code} {r.text[:400]}"
        j = r.json()
        assert isinstance(j, dict)
        for k in ("python", "node", "summary"):
            assert k in j, f"admin deps missing '{k}' key; got {list(j.keys())}"
        # After the upgrade all 13 python packages we bumped must be at latest
        # and NOT flagged vulnerable.
        # cairosvg, oauthlib, filelock, pyjwt, msgpack and black were later removed entirely (CHANGELOG
        # 2026-12-06d "REMOVED 28 backend packages"; Phase 5 REQ-58 trimmed requirements.txt to imports).
        upgraded = {
            "pillow", "certifi", "aiohttp", "urllib3", "pymongo", "dnspython", "pyasn1",
        }
        hits = {p["name"].lower(): p for p in j["python"] if p.get("name", "").lower() in upgraded}
        missing = upgraded - set(hits.keys())
        assert not missing, f"upgraded packages not in report: {missing}"
        still_vuln = [n for n, p in hits.items() if p.get("vulnerable")]
        assert not still_vuln, f"packages still flagged vulnerable after upgrade: {still_vuln}"
        # Sanity on summary.vulnerable count (should be 0 for python/node)
        assert (j["summary"].get("python") or {}).get("vulnerable", 0) == 0, \
            f"python summary still has vulnerabilities: {j['summary']['python']}"
        assert (j["summary"].get("node") or {}).get("vulnerable", 0) == 0, \
            f"node summary still has vulnerabilities: {j['summary']['node']}"
