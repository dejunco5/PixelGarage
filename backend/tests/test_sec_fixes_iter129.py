"""Tests for SEC-001 (resend-verification per-IP throttle), SEC-002 (image MIME
sniffed from bytes, not client label), and SEC-003 (per-user monthly scan
ceiling of 165). Uses direct DB access for setup/teardown."""
import os
import io
import base64
import uuid
import asyncio
import secrets
import datetime as _dt

import pytest
import requests
from PIL import Image
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load backend .env so MONGO_URL / DB_NAME are available regardless of pytest cwd.
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


def _db():
    client = AsyncIOMotorClient(MONGO_URL)
    return client[DB_NAME], client


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


# --- helpers ---------------------------------------------------------------
def _make_png_bytes(color=(120, 30, 200)):
    im = Image.new("RGB", (32, 32), color)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes(color=(30, 200, 120)):
    im = Image.new("RGB", (32, 32), color)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


async def _register_and_verify(email: str, password: str, name: str = "TESTSEC"):
    """Register a throwaway user + inject an email_verifications token + call
    /api/auth/verify-email. Returns a requests.Session with the auth cookies +
    CSRF header pre-set."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import auth as auth_mod  # local backend module

    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/register",
               json={"email": email, "password": password, "name": name,
                     "accepted_terms": True})
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    assert r.json().get("status") == "verification_sent"

    db, client = _db()
    try:
        u = await db.users.find_one({"email": email})
        assert u, f"user {email} not found after register"
        raw = "sec_" + secrets.token_urlsafe(12)
        now = _dt.datetime.now(_dt.timezone.utc)
        exp = now + _dt.timedelta(hours=1)
        await db.email_verifications.insert_one({
            "user_id": u["user_id"],
            "email": email,
            "token_hash": auth_mod.hash_token(raw),
            "created_at": now.isoformat(),
            "expires_at": exp.isoformat(),
            "expires_at_ts": exp,
        })
    finally:
        client.close()

    r2 = s.post(f"{BASE_URL}/api/auth/verify-email", json={"token": raw})
    assert r2.status_code == 200, f"verify failed: {r2.status_code} {r2.text}"
    # Pull CSRF cookie and set header for future writes.
    csrf = s.cookies.get("csrf_token")
    assert csrf, "csrf cookie missing after verify"
    s.headers.update({"X-CSRF-Token": csrf})
    return s, u["user_id"]


async def _delete_user_by_email(email: str):
    db, client = _db()
    try:
        u = await db.users.find_one({"email": email})
        if not u:
            return
        uid = u["user_id"]
        await db.users.delete_one({"user_id": uid})
        await db.car_records.delete_many({"user_id": uid})
        await db.scan_events.delete_many({"user_id": uid})
        await db.user_sessions.delete_many({"user_id": uid})
        await db.email_verifications.delete_many({"user_id": uid})
    finally:
        client.close()


# =========================================================================
# SEC-001: resend-verification per-IP throttle + no account enumeration
# =========================================================================
class TestSEC001ResendVerification:

    def test_threshold_and_generic_response(self):
        # Clear the per-IP rate collection so the budget is fresh (docstring in
        # request calls this out — preview shares egress IP so leftover events
        # from other traffic could otherwise consume the window).
        async def _clear():
            db, client = _db()
            try:
                await db.resend_verify_rate_events.delete_many({})
            finally:
                client.close()
        asyncio.run(_clear())

        # Also register one real unverified user so we can also exercise the
        # "real email" path (must be identical to the fake path).
        real_email = f"sec1_real_{uuid.uuid4().hex[:8]}@pixelgarage.io"
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        rr = s.post(f"{BASE_URL}/api/auth/register",
                    json={"email": real_email, "password": "TestPass9!aB",
                          "name": "SEC1", "accepted_terms": True})
        assert rr.status_code == 200

        fake_email = f"sec1_fake_{uuid.uuid4().hex[:8]}@nowhere.example"

        try:
            statuses = []
            bodies = []
            # Alternate real/fake so we can verify identical responses.
            for i in range(12):
                email = real_email if i % 2 == 0 else fake_email
                r = requests.post(
                    f"{BASE_URL}/api/auth/resend-verification",
                    json={"email": email},
                    headers={"Content-Type": "application/json"},
                    timeout=15,
                )
                statuses.append((email, r.status_code, r.json() if r.headers.get("content-type","").startswith("application/json") else r.text))
                bodies.append((r.status_code, r.text))

            print("SEC-001 statuses:", [(s[1]) for s in statuses])

            codes = [c for (_, c, _) in statuses]
            # Threshold behavior: SOME 200s followed by 429s (order matters).
            assert 200 in codes, f"expected at least one 200 in {codes}"
            assert 429 in codes, f"expected at least one 429 in {codes}"
            # 429 must not appear before any 200 (throttle only kicks in past the cap).
            first_429 = codes.index(429)
            assert 200 in codes[:first_429], f"no 200 before first 429: {codes}"
            # After the first 429, everything MUST be 429 (monotonic).
            assert all(c == 429 for c in codes[first_429:]), \
                f"non-429 after threshold crossed: {codes}"

            # No enumeration: for every pair of a real+fake within the same
            # status bucket, bodies must be identical.
            real_200s = [b for (e, c, b) in statuses if e == real_email and c == 200]
            fake_200s = [b for (e, c, b) in statuses if e == fake_email and c == 200]
            if real_200s and fake_200s:
                assert real_200s[0] == fake_200s[0], \
                    f"enumeration leak: real={real_200s[0]} fake={fake_200s[0]}"
                # And the standard shape is {"ok": true}
                assert real_200s[0] == {"ok": True}, real_200s[0]

            real_429s = [b for (e, c, b) in statuses if e == real_email and c == 429]
            fake_429s = [b for (e, c, b) in statuses if e == fake_email and c == 429]
            if real_429s and fake_429s:
                assert real_429s[0] == fake_429s[0], \
                    f"enumeration leak on 429: real={real_429s[0]} fake={fake_429s[0]}"
        finally:
            asyncio.run(_delete_user_by_email(real_email))
            async def _cleanup():
                db, client = _db()
                try:
                    await db.resend_verify_rate_events.delete_many({})
                finally:
                    client.close()
            asyncio.run(_cleanup())


# =========================================================================
# SEC-002: stored image MIME derived from bytes, not client label
# =========================================================================
class TestSEC002ImageMimeSniffing:

    def _upload_avatar_and_get_media_url(self, session, data_url):
        r = session.put(f"{BASE_URL}/api/profile", json={"picture": data_url})
        assert r.status_code == 200, f"profile update failed: {r.status_code} {r.text}"
        me = session.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 200
        pic = me.json().get("picture")
        assert pic and pic.startswith("/api/media/"), f"unexpected picture ref: {pic}"
        return pic

    def test_spoofed_jpeg_label_on_png_serves_as_png(self):
        email = f"sec2_spoof_{uuid.uuid4().hex[:8]}@pixelgarage.io"
        pw = "TestPass9!aB"
        try:
            s, _uid = asyncio.run(_register_and_verify(email, pw))
            png_bytes = _make_png_bytes()
            b64 = base64.b64encode(png_bytes).decode()
            # SPOOFED label: real PNG bytes but claim data:image/jpeg
            spoofed = f"data:image/jpeg;base64,{b64}"
            media_url = self._upload_avatar_and_get_media_url(s, spoofed)
            r = s.get(f"{BASE_URL}{media_url}")
            assert r.status_code == 200, f"media fetch failed: {r.status_code}"
            ctype = r.headers.get("Content-Type", "")
            print(f"SEC-002 spoofed → Content-Type={ctype}")
            assert ctype.startswith("image/png"), \
                f"expected image/png (sniffed from bytes), got {ctype}"
        finally:
            asyncio.run(_delete_user_by_email(email))

    def test_genuine_jpeg_serves_as_jpeg(self):
        email = f"sec2_true_{uuid.uuid4().hex[:8]}@pixelgarage.io"
        pw = "TestPass9!aB"
        try:
            s, _uid = asyncio.run(_register_and_verify(email, pw))
            jpg_bytes = _make_jpeg_bytes()
            b64 = base64.b64encode(jpg_bytes).decode()
            genuine = f"data:image/jpeg;base64,{b64}"
            media_url = self._upload_avatar_and_get_media_url(s, genuine)
            r = s.get(f"{BASE_URL}{media_url}")
            assert r.status_code == 200
            ctype = r.headers.get("Content-Type", "")
            print(f"SEC-002 genuine → Content-Type={ctype}")
            assert ctype.startswith("image/jpeg"), \
                f"expected image/jpeg for real JPEG, got {ctype}"
        finally:
            asyncio.run(_delete_user_by_email(email))


# =========================================================================
# SEC-003: per-user monthly scan ceiling (165) → 429 on next /api/recognize
# =========================================================================
class TestSEC003MonthlyCeiling:

    def test_ceiling_blocks_further_scans(self):
        email = f"sec3_ceil_{uuid.uuid4().hex[:8]}@pixelgarage.io"
        pw = "TestPass9!aB"
        try:
            s, uid = asyncio.run(_register_and_verify(email, pw))

            async def _seed():
                db, client = _db()
                try:
                    now = _dt.datetime.now(_dt.timezone.utc)
                    docs = [{
                        "user_id": uid,
                        "created_at": now.isoformat(),
                        "ts": now,
                        "job_id": f"seed-sec3-{i}",
                    } for i in range(165)]
                    await db.scan_events.insert_many(docs)
                    count = await db.scan_events.count_documents({"user_id": uid})
                    return count
                finally:
                    client.close()
            n = asyncio.run(_seed())
            assert n >= 165, f"seed count wrong: {n}"

            # Small valid PNG (validates_image needs a real image) — a 1px is fine.
            png_b64 = base64.b64encode(_make_png_bytes()).decode()
            payload = {
                "image_base64": f"data:image/png;base64,{png_b64}",
                "background": {"mode": "default"},
            }
            r = s.post(f"{BASE_URL}/api/recognize", json=payload, timeout=30)
            print(f"SEC-003 recognize @ ceiling → {r.status_code} {r.text[:200]}")
            assert r.status_code == 429, \
                f"expected 429 at ceiling, got {r.status_code}: {r.text}"
            body = r.json()
            detail = body.get("detail", "")
            assert "this month" in str(detail).lower() and "scan limit" in str(detail).lower(), \
                f"detail missing 'this month' + 'scan limit': {detail}"
        finally:
            asyncio.run(_delete_user_by_email(email))
