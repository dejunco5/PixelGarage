"""Phase 9: combined Monday "Weekly health update" email (REQ-97..104, Q-19, Q-20). Mocked email + data only."""
import asyncio
import os
from datetime import datetime, timedelta, timezone

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

from services import health_report as hr

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
NOW = datetime(2020, 6, 8, 9, 0, tzinfo=timezone.utc)  # a Monday, far from any live heartbeat events
TAG = "phase9-test"


def _ev(name, kind, at):
    subj = f"Integration DOWN: {name}" if kind == "down" else f"Integration recovered: {name}"
    return {"subject": subj, "detail": {"integration": name, "status": "down" if kind == "down" else "ok", "tag": TAG},
            "severity": "critical" if kind == "down" else "info", "created_at": at}


def _seed():
    d = NOW - timedelta(days=2)
    at = lambda h, m=0: d.replace(hour=h, minute=m)  # noqa: E731
    return [
        _ev("Redis", "down", at(10)), _ev("Redis", "down", at(10, 15)),  # repeat alert while still down
        _ev("Redis", "up", at(10, 45)),
        _ev("OpenAI moderation", "down", at(12)), _ev("OpenAI moderation", "up", at(12, 20)),
        _ev("OpenAI moderation", "down", at(15)), _ev("OpenAI moderation", "up", at(16)),
        _ev("Object storage", "down", NOW - timedelta(hours=3)),  # never recovered
        _ev("MongoDB", "down", NOW - timedelta(days=9)), _ev("MongoDB", "up", NOW - timedelta(days=8)),  # before window
        _ev("Resend email", "down", NOW - timedelta(days=7, hours=1)),  # began before window, ended inside
        _ev("Resend email", "up", NOW - timedelta(days=7) + timedelta(minutes=30)),
    ]


def test_outage_pairs_and_clipping():
    start = NOW - timedelta(days=7)
    redis = [e for e in _seed() if e["detail"]["integration"] == "Redis"]
    spans, since = hr.outages(redis, start, NOW)
    assert len(spans) == 1 and spans[0][1] - spans[0][0] == timedelta(minutes=45) and since is None
    resend = [e for e in _seed() if e["detail"]["integration"] == "Resend email"]
    spans, _ = hr.outages(resend, start, NOW)
    assert spans == [(start, NOW - timedelta(days=7) + timedelta(minutes=30))]
    mongo = [e for e in _seed() if e["detail"]["integration"] == "MongoDB"]
    assert hr.outages(mongo, start, NOW) == ([], None)


@pytest.mark.parametrize("mins,txt", [(45, "45m"), (80, "1h 20m"), (120, "2h"), (0, "0m")])
def test_fmt_duration(mins, txt):
    assert hr.fmt_duration(timedelta(minutes=mins)) == txt


def _with_db(fn):
    async def go():
        import core.db
        c = AsyncIOMotorClient(os.environ["MONGO_URL"])
        core.db.db = c[os.environ["DB_NAME"]]
        await core.db.db.ops_events.insert_many([dict(e) for e in _seed()])
        try:
            return await fn(core.db.db)
        finally:
            await core.db.db.ops_events.delete_many({"detail.tag": TAG})
            c.close()
    return asyncio.run(go())


def test_q19_service_health_matches_seeded_events():
    rows = _with_db(lambda db: hr.service_health(NOW))
    by = {r["name"]: r for r in rows}
    assert [r["label"] for r in rows] == ["Database", "Object storage", "Cache (Redis)", "Email (Resend)",
                                          "Content checks (OpenAI moderation)"]
    assert by["MongoDB"]["text"] == "Healthy all week"
    assert by["Redis"]["text"] == "1 outage, total downtime 45m"
    assert by["OpenAI moderation"]["text"] == "2 outages, total downtime 1h 20m"
    assert by["Resend email"]["text"] == "1 outage, total downtime 30m"
    assert by["Object storage"]["down_since"] == NOW - timedelta(hours=3)
    assert by["Object storage"]["text"] == "1 outage, total downtime 3h"
    html = hr.health_section_html(rows, {"rows": [], "warnings": []})
    assert html.index("Object storage is down now.") < html.index("Down since Jun 8, 06:00 UTC.") < html.index("Healthy all week")
    assert hr.count_issues(rows, {"warnings": []}) == 4


def test_subjects():
    assert hr.subject_for(0) == "Art Garage weekly health: all healthy"
    assert hr.subject_for(1) == "Art Garage weekly health: 1 issue"
    assert hr.subject_for(2) == "Art Garage weekly health: 2 issues"


# --- send path: build, claim once per ISO week, preview never auto-sends ----------

_DEP = {"python": [], "node": [], "summary": {"python": {"outdated": 0, "major_outdated": 0, "vulnerable": 0},
                                              "node": {"outdated": 0, "major_outdated": 0, "vulnerable": 0}}}


@pytest.fixture()
def send_env(monkeypatch):
    from services import dependency_report as dr
    import services.email
    import core.config
    sent = []

    async def fake_enqueue(to, subject, html, *a, **k):
        sent.append({"to": to, "subject": subject, "html": html})

    async def fake_build(refresh=False):
        return _DEP

    async def fake_usage():
        return {"rows": [{"provider": "openai", "name": "OpenAI moderation", "windows": [{"window": "month", "used": 500000,
                          "limit": 2000000, "percent": 25.0, "reset_at": "2020-07-01T00:00:00+00:00"}], "level": "ok"},
                         {"provider": "database", "name": "Database storage", "percent": 27.1, "level": "ok", "windows": []}],
                "warnings": []}
    real_health = hr.service_health
    monkeypatch.setattr(services.email, "enqueue_email", fake_enqueue)
    monkeypatch.setattr(dr, "build_report", fake_build)
    monkeypatch.setattr(hr, "usage_snapshot", fake_usage)
    monkeypatch.setattr(hr, "service_health", lambda now=None: real_health(NOW))
    monkeypatch.setattr(core.config, "ADMIN_INBOX", "admin-inbox@example.com")
    return dr, sent, lambda v: monkeypatch.setattr(core.config, "IS_LOCAL_DEV", v)


def test_combined_email_content_and_subject(send_env):
    dr, sent, _ = send_env

    async def go(db):
        return await dr.send_weekly_dep_report(force=True)
    res = _with_db(go)
    assert res["sent"] and res["issues"] == 4 and len(sent) == 1
    m = sent[0]
    assert m["to"] == "admin-inbox@example.com" and m["subject"] == "Art Garage weekly health: 4 issues"
    h = m["html"]
    assert "Weekly health update" in h and h.index("Service health") < h.index("Add-ons") < h.index("Backend (Python)")
    assert "is down now." in h and "25.0% (500,000 of 2,000,000 tokens)" in h and "Jul 1, 2020" in h and ">27.1%<" in h


def test_q20_one_email_per_iso_week_in_production(send_env):
    dr, sent, set_local = send_env
    set_local(False)

    async def go(db):
        await db.dep_report_state.delete_one({"_id": "weekly"})
        try:
            r1, r2 = await dr.send_weekly_dep_report(), await dr.send_weekly_dep_report()
            return r1, r2
        finally:
            await db.dep_report_state.delete_one({"_id": "weekly"})
    r1, r2 = _with_db(go)
    assert r1["sent"] and r2 == {"sent": False, "reason": "already_sent_this_week", "week": r1["week"]}
    assert len(sent) == 1


def test_preview_never_auto_sends(send_env):
    dr, sent, set_local = send_env
    set_local(True)

    async def go(db):
        return await dr.send_weekly_dep_report()
    assert _with_db(go) == {"sent": False, "reason": "preview_no_auto_send"}
    assert sent == []


def test_member_403_and_anon_401(fresh_user_client):
    import requests
    assert requests.post(f"{BASE_URL}/api/admin/dependencies/send-report").status_code in (401, 403)
    assert fresh_user_client.post(f"{BASE_URL}/api/admin/dependencies/send-report").status_code == 403
