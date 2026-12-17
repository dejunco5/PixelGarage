"""Phase 26 landmark suggestions (REQ-315–330): level gate, validation, limits, duplicates, approve/reject, 50 XP once
(and through a recompute), withdraw, admin-only queue, privacy (Q-262) and erasure. Isolated DB; the test server
fakes place lookups (no real Nominatim) and moderation."""
import os
import sys
import uuid

import pytest
import requests
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import BASE_URL, login_session, register_and_verify, run_app_coro  # noqa: E402

API = f"{BASE_URL}/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
_http = requests.Session()
ADMIN = ("mobileadmin@example.com", "Admin1234!")
SPOT = (12.3456, 45.6789)  # an empty spot; tests clear their own suggestions and landmarks here


@pytest.fixture(autouse=True, scope="module")
def _clean():
    q = {"lat": {"$gte": 12.0, "$lte": 13.0}}
    DB.landmark_suggestions.delete_many(q)
    DB.landmarks.delete_many({**q, "source": "member"})
    yield
    DB.landmark_suggestions.delete_many(q)
    DB.landmarks.delete_many({**q, "source": "member"})


def _member(level_xp=1250, private=False):
    email = f"sg-{uuid.uuid4().hex[:8]}@example.com"
    register_and_verify(email)
    s = login_session(email)
    DB.users.update_one({"user_id": s.user_id}, {"$set": {"xp": level_xp}})
    if private:
        assert s.put(f"{API}/settings", json={"profileVisibility": "private"}).status_code == 200
    return s


def _admin():
    return login_session(*ADMIN)


def _form(**over):
    base = {"name": "Testville Speed Garage", "category": "garages", "reason": "A 1930s garage where the local racers built their cars.",
            "lat": str(SPOT[0]), "lng": str(SPOT[1])}
    base.update(over)
    return base


def _submit(s, **over):
    return s.post(f"{API}/landmark-suggestions", data=_form(**over), headers={"Content-Type": None})


def _offset(i):  # spread suggestions > 2 km apart so they aren't each other's duplicates
    return {"lat": str(SPOT[0] + 0.03 * i), "name": f"Place {uuid.uuid4().hex[:6]} {i}"}


def test_level_gate():
    s = _member(level_xp=450)  # level 3
    e = s.get(f"{API}/landmark-suggestions/eligibility").json()
    assert e["level"] == 3 and e["eligible"] is False and e["min_level"] == 5
    r = _submit(s)
    assert r.status_code == 403 and "level 5" in r.json()["detail"]
    assert DB.landmark_suggestions.count_documents({"user_id": s.user_id}) == 0


def test_validation_saves_nothing():
    s = _member()
    r = _submit(s, reason="Too short")
    assert r.status_code == 422 and "special" in r.json()["detail"]
    for bad in ({"category": "gas_station"}, {"name": ""}, {"lat": ""}):
        assert _submit(s, **bad).status_code == 422
    assert DB.landmark_suggestions.count_documents({"user_id": s.user_id}) == 0


def test_submit_pending_is_private_q262():
    s, other = _member(), _member()
    r = _submit(s, **_offset(0))
    assert r.status_code == 200, r.text
    sug = r.json()
    assert sug["status"] == "pending" and sug["city"] == "Testville" and sug["country"] == "Testland"
    mine = s.get(f"{API}/landmark-suggestions/mine").json()["items"]
    assert [m["id"] for m in mine] == [sug["id"]]
    assert other.get(f"{API}/landmark-suggestions/mine").json()["items"] == []
    assert other.get(f"{API}/admin/landmark-suggestions").status_code == 403
    assert other.delete(f"{API}/landmark-suggestions/{sug['id']}").status_code == 404
    dup = other.get(f"{API}/landmark-suggestions/duplicates", params={"lat": sug["lat"], "lng": sug["lng"]}).json()["items"]
    assert dup and dup[0]["kind"] == "suggestion" and dup[0]["id"] is None and sug["name"] not in str(dup), \
        "Q-262: another member learns only that something is waiting"
    box = {"w": SPOT[1] - 0.1, "e": SPOT[1] + 0.1, "s": SPOT[0] - 0.1, "n": SPOT[0] + 0.1, "zoom": 18, "layers": "landmarks"}
    assert _http.get(f"{API}/map/view", params=box).json()["pins"]["landmarks"] == []


def test_limits_pending_and_daily():
    s = _member()
    for i in range(3):
        assert _submit(s, **_offset(i + 1)).status_code == 200
    r = _submit(s, **_offset(5))
    assert r.status_code == 429 and "3 suggestions waiting" in r.json()["detail"]
    sid = s.get(f"{API}/landmark-suggestions/mine").json()["items"][0]["id"]
    assert s.delete(f"{API}/landmark-suggestions/{sid}").status_code == 200, "withdraw"
    assert sid not in [x["id"] for x in _admin().get(f"{API}/admin/landmark-suggestions").json()["items"]]
    assert sid not in [x["id"] for x in s.get(f"{API}/landmark-suggestions/mine").json()["items"]]
    assert _submit(s, **_offset(6)).status_code == 200  # 4th saved today (the refused one didn't count)
    for x in s.get(f"{API}/landmark-suggestions/mine").json()["items"]:
        s.delete(f"{API}/landmark-suggestions/{x['id']}")
    assert _submit(s, **_offset(7)).status_code == 200  # 5th: withdrawn ones still count towards the day
    s.delete(f"{API}/landmark-suggestions/{s.get(f'{API}/landmark-suggestions/mine').json()['items'][0]['id']}")
    r = _submit(s, **_offset(8))
    assert r.status_code == 429 and "5 suggestions today" in r.json()["detail"]


def test_duplicates_near_and_similar_name():
    DB.landmarks.insert_one({"id": "lm_sgtest_dup", "name": "Testville Grand Circuit", "category": "race_tracks", "lat": 12.6, "lng": 45.6,
                             "geo": {"type": "Point", "coordinates": [45.6, 12.6]}, "source": "member"})
    s = _member()
    near = s.get(f"{API}/landmark-suggestions/duplicates", params={"lat": 12.6015, "lng": 45.6, "name": "Something else"}).json()["items"]
    assert [d["id"] for d in near] == ["lm_sgtest_dup"] and near[0]["distance_m"] < 300
    named = s.get(f"{API}/landmark-suggestions/duplicates", params={"lat": 12.615, "lng": 45.6, "name": "Grand Circuit Testville"}).json()["items"]
    assert [d["id"] for d in named] == ["lm_sgtest_dup"], "similar name within 2 km"
    far = s.get(f"{API}/landmark-suggestions/duplicates", params={"lat": 12.615, "lng": 45.6, "name": "Harbour Office"}).json()["items"]
    assert far == []


def test_approve_with_edits_xp_once_and_recompute():
    s, admin, other = _member(), _admin(), _member()
    sug = _submit(s, **_offset(9)).json()
    queue = admin.get(f"{API}/admin/landmark-suggestions").json()["items"]
    item = next(q for q in queue if q["id"] == sug["id"])
    assert item["suggester"]["level"] == 5 and item["default_radius_m"] == 200 and "duplicates" in item
    assert other.post(f"{API}/admin/landmark-suggestions/{sug['id']}/approve", json={}).status_code == 403
    r = admin.post(f"{API}/admin/landmark-suggestions/{sug['id']}/approve", json={"category": "car_culture", "radius_m": 400, "name": "Edited Name"})
    assert r.status_code == 200, r.text
    lm = r.json()
    assert lm["source"] == "member" and lm["category"] == "car_culture" and lm["checkin"]["radius_m"] == 400 and lm["name"] == "Edited Name"
    assert admin.post(f"{API}/admin/landmark-suggestions/{sug['id']}/approve", json={}).status_code == 409, "only once"
    xp = DB.users.find_one({"user_id": s.user_id})
    assert xp["landmark_approvals"] == [lm["id"]]
    from services.leveling import compute_xp
    assert compute_xp([], [], 0, 0, 0, [], landmark_approvals=1) == 50
    # Recompute from scratch: the 50 XP is part of the durable record, not a one-off bump.
    DB.users.update_one({"user_id": s.user_id}, {"$set": {"xp": 0}})

    async def recompute():
        from services.gamification import apply_badges
        from core.db import db
        await apply_badges(await db.users.find_one({"user_id": s.user_id}, {"_id": 0}))
    run_app_coro(recompute)
    assert DB.users.find_one({"user_id": s.user_id})["xp"] >= 50
    notes = [n["title"] for n in DB.notifications.find({"user_id": s.user_id})]
    assert notes.count("Landmark approved!") == 1
    detail = other.get(f"{API}/landmarks/{lm['id']}").json()
    assert detail["suggested_by"]["name"] and detail["can_share"] is False
    assert s.get(f"{API}/landmarks/{lm['id']}").json()["can_share"] is True, "creator gets Share"
    assert admin.get(f"{API}/landmarks/{lm['id']}").json()["can_share"] is True
    # Works like a Phase 25 landmark: check-in within range, once.
    assert other.post(f"{API}/landmarks/{lm['id']}/checkin", json={"lat": lm["lat"], "lng": lm["lng"], "accuracy": 5}).status_code == 200
    assert other.post(f"{API}/landmarks/{lm['id']}/checkin", json={"lat": lm["lat"], "lng": lm["lng"]}).status_code == 409


def test_reject_with_reason_and_notification():
    s, admin = _member(), _admin()
    sug = _submit(s, **_offset(11)).json()
    assert admin.post(f"{API}/admin/landmark-suggestions/{sug['id']}/reject", json={"reason": "Bogus"}).status_code == 422
    r = admin.post(f"{API}/admin/landmark-suggestions/{sug['id']}/reject", json={"reason": "Already listed", "note": "See Testville Circuit"})
    assert r.status_code == 200
    mine = s.get(f"{API}/landmark-suggestions/mine").json()["items"][0]
    assert mine["status"] == "rejected" and mine["reject_reason"] == "Already listed"
    n = DB.notifications.find_one({"user_id": s.user_id, "title": "Landmark suggestion reviewed"})
    assert n and "Already listed" in n["body"]
    assert s.delete(f"{API}/landmark-suggestions/{sug['id']}").status_code == 400, "only pending can be withdrawn"


def test_private_suggester_counted_not_named():
    s, admin, viewer = _member(private=True), _admin(), _member()
    sug = _submit(s, **_offset(13)).json()
    lm = admin.post(f"{API}/admin/landmark-suggestions/{sug['id']}/approve", json={}).json()
    d = viewer.get(f"{API}/landmarks/{lm['id']}").json()
    assert d["suggested_by"] == {"private": True} and "creator_id" not in d


def test_erasure_removes_pending_keeps_approved():
    s, admin = _member(), _admin()
    keep = _submit(s, **_offset(15)).json()
    pend = _submit(s, **_offset(17)).json()
    lm = admin.post(f"{API}/admin/landmark-suggestions/{keep['id']}/approve", json={}).json()
    assert s.delete(f"{API}/account").status_code in (200, 204)
    assert DB.landmark_suggestions.count_documents({"id": {"$in": [keep["id"], pend["id"]]}}) == 0
    d = _http.get(f"{API}/landmarks/{lm['id']}").json()
    assert d["suggested_by"] == {"deleted": True}
    assert pend["id"] not in [x["id"] for x in admin.get(f"{API}/admin/landmark-suggestions").json()["items"]]
