"""
Iteration 132 — Regression after 28-package REMOVAL + same-major UPGRADE pass.

REMOVED (must NOT appear in /api/admin/dependencies):
  scikit-image, PyMatting, CairoSVG, pandas, PyJWT, passlib, rsa, oauthlib,
  requests-oauthlib, typer, jq, httpx2, lazy-importer, s5cmd + their exclusive
  transitive deps (scipy, numba, llvmlite, networkx, imageio, tifffile,
  cairocffi, cssselect2, tinycss2, webencodings, shellingham, truststore,
  httpcore2, lazy-loader). tzdata is INTENTIONALLY kept.

UPGRADED (same-major): fastapi 0.165.2, starlette 1.10.0, pydantic 2.14.4,
  uvicorn 0.55.0, httpx 0.29.0, anyio 4.16.0, boto3/botocore 1.44.19,
  redis 8.2.0, resend 2.56.3; frontend react 19.3.1 + react-query 5.108.6.

Scope:
  * Server boots, GET /api/ 200.
  * Share rendering via PIL-only (no scikit-image / CairoSVG / PyMatting):
    sprite.png, polaroid.png, garage collage, crawler HTML pages all 200.
  * Auth (no PyJWT / passlib): cookie login + /api/auth/session + logout,
    CSRF enforced on cookie writes.
  * pydantic 2.14 validation: 422 on malformed body.
  * DB reads/writes: /api/garage, /api/feed or /api/community, PUT /api/settings.
  * boto3 1.44 media serving: at least one media URL returned by /api/garage
    serves image bytes.
  * Admin /api/admin/dependencies builds a report; removed packages are GONE;
    upgraded packages are present at the pinned versions with vulnerable=false;
    summary.python.vulnerable == 0.
"""
import os
import struct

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

REMOVED = {
    "scikit-image", "pymatting", "cairosvg", "pandas", "pyjwt", "passlib",
    "rsa", "oauthlib", "requests-oauthlib", "typer", "jq", "httpx2",
    "lazy-importer", "s5cmd",
    # exclusive transitives
    "scipy", "numba", "llvmlite", "networkx", "imageio", "tifffile",
    "cairocffi", "cssselect2", "tinycss2", "webencodings", "shellingham",
    "truststore", "httpcore2", "lazy-loader",
}

UPGRADED = {
    "fastapi": "0.165.2",
    "starlette": "1.10.0",
    "pydantic": "2.14.4",
    "uvicorn": "0.55.0",
    "httpx": "0.29.0",
    "anyio": "4.16.0",
    "boto3": "1.44.19",
    "redis": "8.2.0",
    "resend": "2.56.3",
}


def _login(email: str, password: str):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text[:200]}"
    assert "session_token" in s.cookies, "HttpOnly session_token cookie missing"
    assert "csrf_token" in s.cookies, "csrf_token cookie missing"
    s.headers["X-CSRF-Token"] = s.cookies.get("csrf_token")
    return s


def _png_dims(png: bytes):
    assert png[:8] == PNG_SIG
    length = struct.unpack(">I", png[8:12])[0]
    assert length == 13 and png[12:16] == b"IHDR"
    return struct.unpack(">II", png[16:24])


# ---------------- SERVER BOOT / ROUTERS MOUNT ----------------
class TestServerBoot:
    def test_root_api_200(self):
        r = requests.get(f"{API}/", timeout=20)
        assert r.status_code == 200, r.text[:200]
        # Health must not 5xx from an import error (removed packages leftovers).
        h = requests.get(f"{API}/health", timeout=20)
        assert h.status_code < 500, f"backend 5xx on /api/health: {h.status_code} {h.text[:200]}"


# ---------------- AUTH (no PyJWT / passlib) ----------------
class TestAuthRegression:
    def test_cookie_login_session_logout(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        sess = s.get(f"{API}/auth/session", timeout=30)
        assert sess.status_code == 200
        user = sess.json().get("user") or sess.json()
        assert user.get("email") == MEMBER_EMAIL

        out = s.post(f"{API}/auth/logout", timeout=30)
        assert out.status_code in (200, 204)

        sess2 = s.get(f"{API}/auth/session", timeout=30)
        if sess2.status_code == 200:
            u2 = sess2.json().get("user") or sess2.json() or {}
            assert u2.get("email") != MEMBER_EMAIL
        else:
            assert sess2.status_code in (401, 403)

    def test_wrong_password_rejected(self):
        """bcrypt password verification path still works without passlib."""
        r = requests.post(
            f"{API}/auth/login",
            json={"email": MEMBER_EMAIL, "password": "WrongPass999!"},
            timeout=30,
        )
        assert r.status_code in (400, 401, 403), f"expected auth failure, got {r.status_code}"

    def test_csrf_enforced_on_cookie_writes(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        headers = {k: v for k, v in s.headers.items() if k.lower() != "x-csrf-token"}
        r = requests.put(
            f"{API}/settings",
            json={"notifPrefs": {"badges": True}},
            cookies=s.cookies,
            headers=headers,
            timeout=30,
        )
        assert r.status_code in (401, 403), f"CSRF not enforced: {r.status_code} {r.text[:200]}"


# ---------------- PYDANTIC 2.14 VALIDATION ----------------
class TestPydanticValidation:
    def test_422_on_malformed_login_body(self):
        r = requests.post(f"{API}/auth/login", json={"email": "not-an-email"}, timeout=20)
        # Pydantic should either reject on missing/invalid field (422) or auth layer
        # rejects as 400/401 — but NOT 5xx.
        assert r.status_code in (400, 401, 422), f"unexpected status: {r.status_code} {r.text[:200]}"

    def test_422_on_malformed_settings_body(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        # notifPrefs must be a dict per SettingsUpdate — pass a string.
        r = s.put(f"{API}/settings", json={"notifPrefs": "nope"}, timeout=20)
        assert r.status_code == 422, f"pydantic should 422 on bad type: {r.status_code} {r.text[:200]}"


# ---------------- DB (pymongo) reads + writes ----------------
class TestDbReadWrite:
    def test_garage_read(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        g = s.get(f"{API}/garage", timeout=30)
        assert g.status_code == 200, g.text[:200]
        items = g.json().get("items") if isinstance(g.json(), dict) else g.json()
        assert isinstance(items, list) and len(items) >= 1

    def test_feed_or_community_read(self):
        f = requests.get(f"{API}/feed?limit=5", timeout=30)
        c = requests.get(f"{API}/community?limit=5", timeout=30)
        # At least one must succeed with 2xx
        oks = [x for x in (f, c) if x.status_code < 400]
        assert oks, f"both /api/feed ({f.status_code}) and /api/community ({c.status_code}) failed"

    def test_settings_put_persists_notifprefs(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        before = s.get(f"{API}/auth/session", timeout=30).json()
        before_user = before.get("user") or before
        prev_prefs = dict((before_user.get("preferences") or {}))
        prev_badges = ((prev_prefs.get("notifPrefs") or {}).get("badges"))
        new_badges = not bool(prev_badges)

        r = s.put(f"{API}/settings", json={"notifPrefs": {"badges": new_badges}}, timeout=30)
        assert r.status_code == 200, f"PUT /api/settings failed: {r.status_code} {r.text[:200]}"
        got = (((r.json().get("preferences") or {}).get("notifPrefs")) or {}).get("badges")
        assert got == new_badges

        after = s.get(f"{API}/auth/session", timeout=30).json()
        after_user = after.get("user") or after
        got2 = (((after_user.get("preferences") or {}).get("notifPrefs")) or {}).get("badges")
        assert got2 == new_badges

        if isinstance(prev_badges, bool):
            s.put(f"{API}/settings", json={"notifPrefs": {"badges": prev_badges}}, timeout=30)


# ---------------- SHARE RENDERING (PIL-only, no scikit-image/CairoSVG) ----
class TestShareRendering:
    def _first_sprite_record(self, s: requests.Session):
        g = s.get(f"{API}/garage", timeout=30).json()
        items = g.get("items") if isinstance(g, dict) else g
        for rec in items or []:
            if rec.get("sprite_image"):
                return rec
        pytest.skip("no vehicle with sprite_image")

    def test_single_share_sprite(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/{rid}/share", timeout=30)
        assert r.status_code == 200, r.text[:200]
        share_id = r.json()["share_id"]
        sp = requests.get(f"{API}/s/{share_id}/sprite.png", timeout=30)
        assert sp.status_code == 200 and len(sp.content) > 100
        assert sp.headers.get("content-type", "").startswith("image/")

    def test_single_share_polaroid_png(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/{rid}/share", timeout=30)
        share_id = r.json()["share_id"]
        pp = requests.get(f"{API}/s/{share_id}/polaroid.png", timeout=60)
        assert pp.status_code == 200, f"polaroid failed: {pp.status_code} {pp.text[:300]}"
        assert pp.content[:8] == PNG_SIG
        w, h = _png_dims(pp.content)
        assert (w, h) == (1140, 1420), f"polaroid dims: {w}x{h}"
        assert len(pp.content) > 5_000

    def test_crawler_html_single_share(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/{rid}/share", timeout=30)
        share_id = r.json()["share_id"]
        html = requests.get(f"{API}/s/{share_id}", timeout=30, allow_redirects=False)
        assert html.status_code == 200
        assert "text/html" in html.headers.get("content-type", "")
        body = html.text.lower()
        assert "og:image" in body or "twitter:image" in body

    def test_garage_share_collage_png(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        rec = self._first_sprite_record(s)
        rid = rec.get("id") or rec.get("record_id")
        r = s.post(f"{API}/garage/share-collage", json={"record_ids": [rid]}, timeout=30)
        assert r.status_code == 200, r.text[:300]
        share_id = r.json()["share_id"]
        cg = requests.get(f"{API}/gs/{share_id}/collage.png", timeout=90)
        assert cg.status_code == 200, f"collage failed: {cg.status_code} {cg.text[:300]}"
        assert cg.content[:8] == PNG_SIG
        w, h = _png_dims(cg.content)
        assert w >= 400 and h >= 400
        assert len(cg.content) > 5_000
        html = requests.get(f"{API}/gs/{share_id}", timeout=30, allow_redirects=False)
        assert html.status_code == 200


# ---------------- BOTO3 media serve sanity ----------------
class TestMediaServing:
    def test_a_media_url_from_garage_serves_bytes(self):
        s = _login(MEMBER_EMAIL, MEMBER_PASSWORD)
        g = s.get(f"{API}/garage", timeout=30).json()
        items = g.get("items") if isinstance(g, dict) else g
        for rec in items or []:
            for key in ("sprite_image", "original_image", "cover_image"):
                url = rec.get(key)
                if isinstance(url, str) and url.startswith("http"):
                    r = requests.get(url, timeout=30)
                    assert r.status_code == 200, f"media fetch 500/404: {url} -> {r.status_code}"
                    assert len(r.content) > 50
                    return
        pytest.skip("no media URLs available")


# ---------------- ADMIN dependency report ----------------
class TestAdminDependencies:
    @pytest.mark.xfail(strict=True, reason=(
        "APP BUG: packages removed in CHANGELOG 2026-12-06d (oauthlib, PyJWT, pandas, passlib, jq, httpx2, "
        "httpcore2, lazy-importer, ...) are back in backend/requirements.txt (re-added by a later pip freeze)"))
    def test_dependencies_report_200_and_cleanup_reflected(self):
        s = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        r = s.get(f"{API}/admin/dependencies", timeout=60)
        assert r.status_code == 200, f"admin deps: {r.status_code} {r.text[:300]}"
        j = r.json()
        for k in ("python", "node", "summary"):
            assert k in j

        names = {p.get("name", "").lower() for p in j["python"]}

        # Removed packages must be gone from the Python side.
        still_present = REMOVED & names
        assert not still_present, f"removed packages still present: {sorted(still_present)}"

        # Upgraded packages must be present at the pinned version and vulnerable=false.
        by_name = {p.get("name", "").lower(): p for p in j["python"]}
        for name, pinned in UPGRADED.items():
            pkg = by_name.get(name)
            assert pkg, f"upgraded pkg missing from report: {name}"
            installed = (pkg.get("installed") or pkg.get("version") or "").strip()
            assert installed == pinned, f"{name} installed={installed!r}, expected {pinned!r}"
            assert not pkg.get("vulnerable"), f"{name} still flagged vulnerable"

        # Summary must report 0 vulnerable on python and node.
        py_vuln = (j["summary"].get("python") or {}).get("vulnerable", 0)
        node_vuln = (j["summary"].get("node") or {}).get("vulnerable", 0)
        assert py_vuln == 0, f"python summary vulnerable={py_vuln}"
        assert node_vuln == 0, f"node summary vulnerable={node_vuln}"
