"""Batch 13: an integration DOWN alert is marked resolved once a later "recovered" event exists,
so the admin dashboard stops showing a stale "<integration> down" alert."""
import uuid
from datetime import datetime, timedelta, timezone

from test_phase12 import API, _db, _users, _run, _cleanup_user


def test_system_health_marks_recovered_down_alerts_resolved():
    emails, (admin, member) = _users(2)
    _db(lambda db: db.users.update_one({"email": emails[0]}, {"$set": {"is_admin": True}}))
    name = f"Test svc {uuid.uuid4().hex[:6]}"
    now = datetime.now(timezone.utc)
    ev = lambda subj, mins, sev: {"subject": f"Integration {subj}: {name}", "severity": sev,
                                 "detail": {"integration": name}, "created_at": now - timedelta(minutes=mins)}
    _db(lambda db: db.ops_events.insert_many([ev("recovered", 30, "info"), ev("DOWN", 20, "critical")]))

    def down_resolved():
        ops = admin.get(f"{API}/admin/system-health").json()["ops_events"]
        assert all(isinstance(e["resolved"], bool) for e in ops)
        return next(e["resolved"] for e in ops if e["subject"] == f"Integration DOWN: {name}")

    try:
        assert member.get(f"{API}/admin/system-health").status_code in (401, 403)
        assert down_resolved() is False  # an earlier recovery doesn't count
        _db(lambda db: db.ops_events.insert_one(ev("recovered", 10, "info")))
        assert down_resolved() is True
        _db(lambda db: db.ops_events.insert_one(ev("DOWN", 5, "critical")))
        ops = admin.get(f"{API}/admin/system-health").json()["ops_events"]
        mine = [e["resolved"] for e in ops if e["subject"] == f"Integration DOWN: {name}"]
        assert mine == [False, True]  # newest DOWN after the recovery is live again
    finally:
        _db(lambda db: db.ops_events.delete_many({"detail.integration": name}))
        for e in emails:
            _run(_cleanup_user(e))
