"""Phase 27 landmark rewards (REQ-331–345): stamp XP once (and through recompute), each badge family, collection
progress, stickiness, Passport card privacy, Explorers order and ties, the Weekly Challenge rotation, and
"Spotted at" (exact vs approximate, route max 3 in order). Isolated DB; test data uses `lm_QR*` / `sp27-*` ids."""
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import BASE_URL, login_session, register_and_verify, run_app_coro  # noqa: E402

import badges  # noqa: E402
from services import challenge  # noqa: E402

API = f"{BASE_URL}/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
_http = requests.Session()
CATS = ["race_tracks", "roads_passes", "car_culture", "garages", "transport_museums", "airports", "marinas_harbours",
        "heritage_rail", "space", "cycling", "offroad"]
CONTINENTS = ["Europe", "Asia", "Africa", "North America", "South America", "Oceania"]


def _row(i, lat, lng, category="garages", radius=300, country="Testland", continent="Europe"):
    return {"qid": f"QR{i}", "label": f"Reward Test {i}", "category": category, "class": "test", "lat": lat, "lng": lng,
            "country": country, "continent": continent, "city": "Testville", "photo": None,
            "checkin": {"mode": "point", "radius_m": radius, "accuracy_cap_m": 100}, "waypoints": []}


ROWS = [_row(1, -40.0, -60.0)] + [_row(10 + k, -41.0, -61.0 + 0.1 * k) for k in range(4)]  # 4 along a route line


@pytest.fixture(scope="module", autouse=True)
def seeded(tmp_path_factory):
    path = tmp_path_factory.mktemp("lm27") / "set.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in ROWS) + "\n")
    from services.landmarks import import_landmarks
    run_app_coro(lambda: import_landmarks(path))
    yield
    DB.landmarks.delete_many({"id": {"$regex": "^lm_QR"}})
    DB.landmark_checkins.delete_many({"landmark_id": {"$regex": "^lm_QR"}})
    DB.car_records.delete_many({"id": {"$regex": "^sp27-"}})
    DB.routes.delete_many({"id": {"$regex": "^sp27-"}})


def _member(private=False):
    email = f"rw-{uuid.uuid4().hex[:8]}@example.com"
    register_and_verify(email)
    s = login_session(email)
    if private:
        assert s.put(f"{API}/settings", json={"profileVisibility": "private"}).status_code == 200
    return s


def _apply(uid):
    async def go():
        from services.gamification import apply_badges
        from core.db import db
        return await apply_badges(await db.users.find_one({"user_id": uid}, {"_id": 0}))
    return run_app_coro(go)


def _stamp(uid, lid, category="garages", country="Testland", continent="Europe", private=False, days_ago=0):
    DB.landmark_checkins.insert_one({"id": f"lmci_{uuid.uuid4().hex[:10]}", "landmark_id": lid, "user_id": uid,
                                     "user_name": "Tester", "user_private": private, "category": category,
                                     "country": country, "continent": continent,
                                     "checked_in_at": (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()})


def _earned(uid):
    return set(DB.users.find_one({"user_id": uid}).get("earned_badges") or [])


def test_badge_names_unique_and_table_complete():
    names = [b["name"] for b in badges.BADGES]
    assert len(names) == len(set(names)), "no reused badge names"
    ids = {b[0] for b in badges.LANDMARK_BADGES}
    assert len(ids) == 24 and sum(i.startswith("lm_cat_") for i in ids) == 11 and sum(i.startswith("lm_col_") for i in ids) == 3


def test_stamp_xp_once_and_through_recompute():
    s = _member()
    r = s.post(f"{API}/landmarks/lm_QR1/checkin", json={"lat": -40.0, "lng": -60.0, "accuracy": 5})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["xp_gained"] == 25 and "lm_stamps_1" in [b["id"] for b in body["new_badges"]]
    xp1 = DB.users.find_one({"user_id": s.user_id})["xp"]
    assert s.post(f"{API}/landmarks/lm_QR1/checkin", json={"lat": -40.0, "lng": -60.0}).status_code == 409
    DB.users.update_one({"user_id": s.user_id}, {"$set": {"xp": 0}})
    _apply(s.user_id)
    _apply(s.user_id)
    u = DB.users.find_one({"user_id": s.user_id})
    assert u["xp"] == xp1 and u["landmark_stamps"] == ["lm_QR1"], "25 XP kept through recompute, never doubled"
    from services.leveling import compute_xp
    assert compute_xp([], [], 0, 0, 0, [], landmark_stamps=2) == 50


def test_badge_families_and_grand_tour():
    s = _member()
    for i, cat in enumerate(CATS):
        _stamp(s.user_id, f"lm_QRfake{i}", category=cat, country=f"Country {i % 4}", continent=CONTINENTS[i % 6])
    _apply(s.user_id)
    got = _earned(s.user_id)
    assert {f"lm_cat_{c}" for c in CATS} <= got
    assert {"lm_stamps_1", "lm_stamps_10", "lm_countries_3", "lm_continents_6", "lm_grand_tour"} <= got
    assert not {"lm_stamps_25", "lm_countries_10"} & got


def test_collection_progress_award_and_stickiness():
    s = _member()
    f1 = badges.COLLECTIONS["f1"]
    for lid in f1[:2]:
        _stamp(s.user_id, lid, category="race_tracks")
    _apply(s.user_id)
    prof = s.get(f"{API}/profile").json()
    col = next(b for b in prof["badges"] if b["id"] == "lm_col_f1")
    assert col["progress"] == {"current": 2, "target": len(f1)} and not col["earned"]
    for lid in f1[2:]:
        _stamp(s.user_id, lid, category="race_tracks")
    _apply(s.user_id)
    assert "lm_col_f1" in _earned(s.user_id)
    DB.landmark_checkins.delete_many({"user_id": s.user_id})
    _apply(s.user_id)
    assert {"lm_col_f1", "lm_cat_race_tracks", "lm_stamps_10"} <= _earned(s.user_id), "landmark badges are sticky"


def test_passport_card_and_privacy():
    pub, priv, viewer = _member(), _member(private=True), _member()
    for s in (pub, priv):
        for k in range(4):
            _stamp(s.user_id, f"lm_QRp{k}", country=f"C{k % 2}", continent="Europe", days_ago=k)
    card = viewer.get(f"{API}/users/{pub.user_id}/public").json()["passport"]
    assert card["stamps"] == 4 and card["countries"] == 2 and card["continents"] == 1
    assert [x["landmark_id"] for x in card["latest"]] == ["lm_QRp0", "lm_QRp1", "lm_QRp2"]
    assert priv.get(f"{API}/profile").json()["passport"]["stamps"] == 4, "visible to the member themself"
    other = viewer.get(f"{API}/users/{priv.user_id}/public").json()
    assert other.get("is_private") and "passport" not in other, "a private member's card is hidden from others"


def test_explorers_order_ties_and_privacy():
    a, b, c, p = _member(), _member(), _member(), _member(private=True)
    for s, countries in ((a, ["X", "Y", "Y"]), (b, ["X", "X", "X"]), (c, ["X", "Y", "Z"])):
        for k, ctry in enumerate(countries):
            _stamp(s.user_id, f"lm_QRlb{k}", country=ctry)
    for k in range(9):
        _stamp(p.user_id, f"lm_QRlb{k}", private=True)

    async def rows():
        from routes import community
        return (await community._compute_leaderboard_rows(None))["landmarks"][0]
    ranked = [r["_id"] for r in run_app_coro(rows) if r["_id"] in {a.user_id, b.user_id, c.user_id, p.user_id}]
    assert ranked == [c.user_id, a.user_id, b.user_id], "stamps, then countries"
    assert p.user_id not in ranked
    # Ties on stamps and countries break by member id: same inputs, same order every run.
    d, e = sorted([_member(), _member()], key=lambda x: x.user_id)
    for s in (e, d):
        _stamp(s.user_id, "lm_QRtie0", country="Q")
    again = [r["_id"] for r in run_app_coro(rows) if r["_id"] in {d.user_id, e.user_id}]
    assert again == [d.user_id, e.user_id]


def test_rotation_keeps_this_week_order_and_style_weeks():
    w51 = datetime(2026, 12, 16, tzinfo=timezone.utc)
    assert challenge.active_challenge(w51)["id"] == "live_direct", "this week's goal is unchanged"
    ids = [c["id"] for c in challenge.CHALLENGES]
    assert len(ids) == 32 and ids.index("landmark_week") == 15 and ids[-1] == "heritage_run"
    old_order = [i for i in ids if i not in ("landmark_week", "heritage_run")]
    before = ["exotic_hunt", "go_green", "two_wheels", "red_alert", "keep_trucking", "road_warriors", "trip_stack", "scenic_week",
              "jdm_week", "german_week", "supercharged", "kei_craze", "british_invasion", "bonjour", "k_wave", "scandi_style",
              "muscle_up", "set_sail", "sky_high", "suv_surge", "long_roof_love", "vintage_vault", "livery_hunt",
              "coastal_cruise", "summit_seekers", "city_sprints", "marathon_miles", "gpx_gurus", "scenic_society", "live_direct"]
    assert old_order == before, "existing goals keep their order"
    seen, style = [], []
    for k in range(1, 97):
        ch = challenge.active_challenge(w51 + timedelta(weeks=k))
        (style if ch["kind"] == "style" else seen).append(ch["id"])
    assert len(style) == 32 and all(challenge.active_challenge(w51 + timedelta(weeks=k))["kind"] == "style"
                                    for k in range(1, 97) if challenge.week_number(w51 + timedelta(weeks=k)) % 3 == 2)
    assert set(seen[:32]) == set(ids) and len(set(seen[:32])) == 32, "every goal once per 32 non-style weeks, no skips"


def test_landmark_goal_counts_community_checkins():
    s = _member()
    start = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    _stamp(s.user_id, "lm_QRg1", category="race_tracks")
    _stamp(s.user_id, "lm_QRg2", category="airports")
    goal = next(c for c in challenge.CHALLENGES if c["id"] == "heritage_run")
    week = next(c for c in challenge.CHALLENGES if c["id"] == "landmark_week")
    assert run_app_coro(lambda: challenge._landmark_total(goal, start, user_id=s.user_id)) == 1, "category goal"
    assert run_app_coro(lambda: challenge._landmark_total(week, start, user_id=s.user_id)) == 2


def _vehicle(lat, lng, precision):
    rid = f"sp27-{uuid.uuid4().hex[:8]}"
    DB.car_records.insert_one({"id": rid, "user_id": "u_sp27", "make": "Test", "model": "Car", "lat": lat, "lng": lng,
                               "location_precision": precision, "collected": True,
                               "created_at": datetime.now(timezone.utc).isoformat()})
    return rid


def test_spotted_at_vehicle_exact_vs_approximate():
    near = _vehicle(-40.0005, -60.0, "exact")
    fuzzy = _vehicle(-40.0005, -60.0, "obscured")
    far = _vehicle(-40.02, -60.0, "exact")
    assert [x["id"] for x in _http.get(f"{API}/spotted/vehicle/{near}").json()["items"]] == ["lm_QR1"]
    assert _http.get(f"{API}/spotted/vehicle/{fuzzy}").json()["items"] == [], "approximate never links"
    assert _http.get(f"{API}/spotted/vehicle/{far}").json()["items"] == []
    assert DB.car_records.find_one({"id": near})["spotted_landmarks"]["items"][0]["id"] == "lm_QR1", "cached on the record"


def test_spotted_at_route_max_three_in_order():
    rid = f"sp27-{uuid.uuid4().hex[:8]}"
    pts = [{"lat": -41.0, "lng": -61.0 + 0.3 * i / 300} for i in range(301)][::-1]  # east → west along all 4
    DB.routes.insert_one({"id": rid, "user_id": "u_sp27", "visibility": "public", "points": pts, "path": pts[::10],
                          "created_at": datetime.now(timezone.utc).isoformat()})
    items = _http.get(f"{API}/spotted/route/{rid}").json()["items"]
    assert [x["id"] for x in items] == ["lm_QR13", "lm_QR12", "lm_QR11"], "at most 3, in the order passed"
    DB.routes.update_one({"id": rid}, {"$set": {"visibility": "private"}})
    assert _http.get(f"{API}/spotted/route/{rid}").json()["items"] == [], "hidden routes link nothing for others"


def test_spa_label_fix_and_full_f1_calendar():
    from services.landmarks import LABEL_FIXES, doc_from_row
    assert badges.COLLECTIONS["f1"][11] == "lm_Q172851" and len(badges.COLLECTIONS["f1"]) == 24
    row = json.loads(next(line for line in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                            "data", "landmarks", "final_set.jsonl")) if '"Q172851"' in line))
    assert row["label"] == LABEL_FIXES["Q172851"] == doc_from_row({**row, "label": "Spa-Francochamps Circuit"})["name"]
    assert _http.get(f"{API}/landmarks/lm_Q172851").json()["name"] == "Circuit de Spa-Francorchamps", "migrated"

    async def again():
        from services.landmarks import apply_label_fixes
        return await apply_label_fixes()
    assert run_app_coro(again) == 0, "idempotent"


def test_route66_additions_imported_and_collected():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "landmarks", "route66_additions.jsonl")
    rows = [json.loads(line) for line in open(path)]
    assert len(rows) == 11 and all(r["qid"] and r["source"].startswith("route66 (wiki") for r in rows)
    ids = {f"lm_{r['qid']}" for r in rows}
    assert ids <= set(badges.COLLECTIONS["route66"]) and len(set(badges.COLLECTIONS["route66"])) == 33
    for lid in ids:
        assert _http.get(f"{API}/landmarks/{lid}").status_code == 200, lid
