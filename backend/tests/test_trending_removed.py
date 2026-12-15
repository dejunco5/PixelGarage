"""The trending-route board, its endpoint and the "Your route is trending" notification were removed (small batch 2).
Old trending notifications already in the database are kept and still list under Spotlights."""
import uuid
from datetime import datetime, timezone

from test_phase12 import API, _db, _users, _run, _cleanup_user


def test_trending_endpoint_gone_and_legacy_notifications_still_list():
    emails, (s,) = _users(1)
    nid = f"ntf_legacy_{uuid.uuid4().hex[:8]}"
    try:
        assert s.get(f"{API}/routes/trending").status_code == 404  # now just an unknown route id
        _db(lambda db: db.notifications.insert_one({
            "id": nid, "user_id": s.user_id, "type": "trending", "title": "Trending route!",
            "body": 'Your route "Old" is the community\'s trending route this week.', "icon": "Route",
            "link": "/routes/old", "read": False, "created_at": datetime.now(timezone.utc).isoformat()}))
        r = s.get(f"{API}/notifications", params={"type": "spotlight,trending"})
        assert r.status_code == 200
        assert nid in [n["id"] for n in r.json()["items"]]
    finally:
        _db(lambda db: db.notifications.delete_many({"id": nid}))
        for e in emails:
            _run(_cleanup_user(e))
