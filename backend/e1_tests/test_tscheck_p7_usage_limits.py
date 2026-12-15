"""Phase 7 usage limits: access control + warning logic via planted readings (env 'preview')."""
import datetime as dt

import httpx
import pytest

from conftest import API, ADMIN_EMAIL, MEMBER_EMAIL, login, mdb

ENV = "preview"


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _plant(provider, window, used, limit, reset_s):
    n = _now()
    mdb.usage_readings.update_one(
        {"env": ENV, "provider": provider, "window": window},
        {"$set": {"limit": limit, "used": used, "reset_seconds": reset_s, "reset_at": n + dt.timedelta(seconds=reset_s),
                  "updated_at": n, "expire_at": n + dt.timedelta(days=1), "tscheck": True}}, upsert=True)


@pytest.fixture
def planted():
    ids = []
    yield ids
    mdb.usage_readings.delete_many({"env": ENV, "tscheck": True})
    for i in ids:
        mdb.usage_events.delete_one({"_id": i})


def _get(c):
    r = c.get("/admin/usage-limits")
    assert r.status_code == 200, r.text
    return r.json()


def _warn(d, p):
    return next((w for w in d["warnings"] if w["provider"] == p), None)


def test_access_control():
    assert httpx.get(f"{API}/admin/usage-limits").status_code == 401
    assert login(MEMBER_EMAIL).get("/admin/usage-limits").status_code == 403
    d = _get(login(ADMIN_EMAIL))
    assert {r["provider"] for r in d["rows"]} >= {"openai", "resend", "database", "object_storage"}


def test_warning_logic(planted):
    c = login(ADMIN_EMAIL)
    _plant("openai", "tokens", 85, 100, 3 * 86400)
    _plant("openai", "requests", 99, 100, 30)  # short window: listed but not alerted
    _plant("resend", "monthly", 820, 1000, 10 * 86400)
    d = _get(c)
    w = _warn(d, "openai"); assert w and w["level"] == "warning" and w["percent"] == 85.0 and w["window"] == "tokens"
    assert w["reset_at"]
    r = _warn(d, "resend"); assert r and r["level"] == "warning" and r["percent"] == 82.0
    row = next(x for x in d["rows"] if x["provider"] == "openai")
    short = next(x for x in row["windows"] if x["window"] == "requests")
    assert short["long_window"] is False and short["level"] == "ok"
    # critical >= 95 on a long window, with hint
    _plant("resend", "monthly", 960, 1000, 10 * 86400)
    r = _warn(_get(c), "resend"); assert r["level"] == "critical" and r["hint"]
    # auto-clear
    _plant("openai", "tokens", 10, 100, 3 * 86400)
    _plant("resend", "monthly", 100, 1000, 10 * 86400)
    d = _get(c)
    assert _warn(d, "openai") is None and _warn(d, "resend") is None


def test_short_window_only_no_warning(planted):
    c = login(ADMIN_EMAIL)
    _plant("openai", "requests", 99, 100, 30)
    assert _warn(_get(c), "openai") is None


def test_429_event_is_red(planted):
    c = login(ADMIN_EMAIL)
    ins = mdb.usage_events.insert_one({"env": ENV, "provider": "openai", "type": "insufficient_quota",
                                       "at": _now(), "expire_at": _now() + dt.timedelta(days=1), "tscheck": True})
    planted.append(ins.inserted_id)
    w = _warn(_get(c), "openai")
    assert w and w["level"] == "critical" and w["hint"] and "429" in (w["reason"] or "")
