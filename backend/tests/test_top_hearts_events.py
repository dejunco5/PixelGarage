"""Small batch 7: Hall of fame › Most loved ranks public events in with vehicles and routes (`events=true`).
Only hearted, public events; never private/unlisted. Without the flag the list stays vehicles + routes (crown/spotlight callers)."""
import uuid
from datetime import datetime, timedelta, timezone

from conftest import recount_hearts
from test_phase12 import API, _db, _users, _run, _cleanup_user


def test_top_hearts_includes_public_events_only():
    emails, (s,) = _users(1)
    tag = uuid.uuid4().hex[:6]
    now = datetime.now(timezone.utc)
    ev = lambda i, vis: {"id": f"th-ev-{tag}-{i}", "title": f"TH {tag} {i}", "creator_id": s.user_id, "status": "active",
                         "visibility": vis, "type": "Meet", "start_at": (now + timedelta(days=3)).isoformat(),
                         "end_at": (now + timedelta(days=3, hours=2)).isoformat(), "event_tz": "UTC",
                         "location": {"name": "Lot", "lat": 1.0, "lng": 1.0}, "created_at": now.isoformat()}
    events = [ev(0, "public"), ev(1, "private"), ev(2, "unlisted"), ev(3, "public")]  # 3 has no hearts
    _db(lambda db: db.events.insert_many([dict(e) for e in events]))
    hearts = [{"target_type": "event", "target_id": f"th-ev-{tag}-{i}", "user_id": f"th-fan-{tag}-{i}-{k}", "reaction": "heart",
               "created_at": now.isoformat()} for i in (0, 1, 2) for k in range(500)]  # enough to top any board
    _db(lambda db: db.reactions.insert_many(hearts))
    _db(lambda db: recount_hearts(db, [("event", f"th-ev-{tag}-{i}") for i in (0, 1, 2)]))
    try:
        items = s.get(f"{API}/community/top-hearts", params={"limit": 6, "events": "true"}).json()
        mine = [it for it in items if it["id"].startswith(f"th-ev-{tag}")]
        assert [it["id"] for it in mine] == [f"th-ev-{tag}-0"], items  # public + hearted only
        top = mine[0]
        assert top["kind"] == "event" and top["hearts"] == 500 and top["label"] == f"TH {tag} 0"
        assert top["start_at"] and "cover_image" in top
        assert items[0]["id"] == top["id"]  # ranked together by hearts
        # Default (no flag): vehicles + routes only.
        plain = s.get(f"{API}/community/top-hearts", params={"limit": 6}).json()
        assert all(it["kind"] in ("vehicle", "route") for it in plain)
    finally:
        _db(lambda db: db.reactions.delete_many({"user_id": {"$regex": f"^th-fan-{tag}-"}}))
        _db(lambda db: db.events.delete_many({"id": {"$regex": f"^th-ev-{tag}-"}}))
        for e in emails:
            _run(_cleanup_user(e))
