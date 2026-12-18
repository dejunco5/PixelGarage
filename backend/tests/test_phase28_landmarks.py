"""Phase 28 landmark refinements (REQ-346–358): Encyclopedia library, Community check-ins feed and Garage passport
(search, filters, sorts, privacy), About / credit / More info presence and absence, the Wikipedia/Wikidata data script
(mocked: no real calls), admin hide/restore on every listing + passport + refused check-in, collection targets, Hall of
Fame, index-backed queries and the "Suggest a landmark" entry point. Isolated DB; test landmarks use `lm_QP28*` ids."""
import json
import os
import sys
import uuid
from pathlib import Path

import pytest
import requests
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts" / "landmarks"))
from conftest import BASE_URL, login_session, register_and_verify, run_app_coro  # noqa: E402

import badges  # noqa: E402
import wiki_content as wc  # noqa: E402

API = f"{BASE_URL}/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
ADMIN = ("mobileadmin@example.com", "Admin1234!")
_http = requests.Session()


def _row(qid, label, lat, lng, category="race_tracks", country="Zedland", **extra):
    return {"qid": qid, "label": label, "category": category, "class": "test", "lat": lat, "lng": lng, "country": country,
            "continent": "Europe", "city": "Zedville", "photo": None,
            "checkin": {"mode": "point", "radius_m": 300, "accuracy_cap_m": 100}, "waypoints": [], **extra}


ROWS = [
    _row("QP28A", "Zebra Test Ring", -50.0, 100.0, summary="The Zebra Test Ring is a motor racing circuit used only by tests. It opened long ago.",
         facts=[{"key": "opened", "label": "Opened", "value": "1948"}, {"key": "length", "label": "Length", "value": "5.891 km"},
                {"key": "website", "label": "Official website", "value": "example.com", "href": "https://example.com"}]),
    _row("QP28B", "Yak Valley Garage", -50.01, 100.0, category="garages"),
    _row("QP28C", "Xylo Pass Airfield", -50.05, 100.0, category="airports", country="Ypsiland"),
    _row("QP28D", "Curated Zed Works", -50.02, 100.01, category="garages", reason="A curated reason for the test garage",
         summary="Should not be shown because the curated reason wins."),
]
IDS = [f"lm_{r['qid']}" for r in ROWS]


@pytest.fixture(scope="module", autouse=True)
def seeded(tmp_path_factory):
    path = tmp_path_factory.mktemp("lm28") / "set.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in ROWS) + "\n")
    from services.landmarks import import_landmarks
    run_app_coro(lambda: import_landmarks(path))
    yield
    DB.landmarks.delete_many({"id": {"$in": IDS}})
    DB.landmark_checkins.delete_many({"landmark_id": {"$in": IDS}})
    DB.reactions.delete_many({"target_id": {"$in": IDS}})


def _member(private=False):
    email = f"p28-{uuid.uuid4().hex[:8]}@example.com"
    register_and_verify(email)
    s = login_session(email)
    if private:
        assert s.put(f"{API}/settings", json={"profileVisibility": "private"}).status_code == 200
    return s


def _checkin(s, lid):
    lm = DB.landmarks.find_one({"id": lid})
    r = s.post(f"{API}/landmarks/{lid}/checkin", json={"lat": lm["lat"], "lng": lm["lng"], "accuracy": 5})
    assert r.status_code == 200, r.text
    return r.json()


def _heart(s, lid):
    assert s.post(f"{API}/community/react", json={"target_type": "landmark", "target_id": lid, "reaction": "heart"}).status_code == 200


@pytest.fixture(scope="module")
def visits():
    """A (public) checks in at A, B, C; P (private) at A; A gets 2 hearts, C 1."""
    a, p, h = _member(), _member(private=True), _member()
    for lid in ("lm_QP28A", "lm_QP28B", "lm_QP28C"):
        _checkin(a, lid)
    _checkin(p, "lm_QP28A")
    _heart(a, "lm_QP28A")
    _heart(h, "lm_QP28A")
    _heart(h, "lm_QP28C")
    return {"a": a, "p": p, "h": h}


# ---------- data script (mocked, REQ-358) ----------

class _FakeFetcher:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def get_json(self, url, params):
        self.calls.append((url, dict(params)))
        return self.answers(url, params)


def test_wiki_script_batches_and_parses_without_network():
    titles = [f"Place {i}" for i in range(45)]

    def answers(url, params):
        assert url == wc.WIKIPEDIA and params["exintro"] == 1 and params["exsentences"] == 3
        names = params["titles"].split("|")
        assert len(names) <= 20, "within the extracts API limit"
        return {"query": {"redirects": [{"from": "Place 0", "to": "Place Zero"}],
                          "pages": [{"title": "Place Zero" if n == "Place 0" else n,
                                     "extract": f"{n} (pronunciation: [pleɪs]) is a place. It has a long history. More."} for n in names]}}
    f, cache = _FakeFetcher(answers), {}
    wc.fetch_extracts(f, titles, cache)
    assert len(f.calls) == 3 and set(cache) == set(titles), "20 per request; redirects map back to the stored title"
    assert wc.clean_summary(cache["Place 0"]) == "Place 0 is a place. It has a long history. More."
    assert wc.clean_summary("Too short.") == ""

    def ents(url, params):
        ids = params["ids"].split("|")
        assert url == wc.WIKIDATA and len(ids) <= 50
        return {"entities": {q: {"claims": {"P999": [], "P571": []}} for q in ids}}
    f2, c2 = _FakeFetcher(ents), {}
    wc.fetch_entities(f2, [f"Q{i}" for i in range(120)], c2, "claims")
    assert len(f2.calls) == 3 and all(set(v) <= wc.PIDS for v in c2.values()), "50 per request; only the used properties kept"


def _claim(value):
    return {"rank": "normal", "mainsnak": {"datavalue": {"value": value}}}


def test_facts_per_category_with_units_and_absence():
    claims = {
        "P571": [_claim({"time": "+1948-10-02T00:00:00Z", "precision": 11})],
        "P2043": [_claim({"amount": "+3.66", "unit": "http://www.wikidata.org/entity/Q253276"})],  # miles
        "P2044": [_claim({"amount": "+83", "unit": "http://www.wikidata.org/entity/Q3710"})],  # feet
        "P238": [_claim("LHR")], "P239": [_claim("EGLL")], "P856": [_claim("https://www.example.org/")],
        "P137": [_claim({"id": "Q1"})], "P1083": [_claim({"amount": "+150000"})],
    }
    labels = {"Q1": "Test Operator Ltd"}
    track = {f["key"]: f["value"] for f in wc.facts_for("race_tracks", claims, labels)}
    assert track == {"opened": "1948", "length": "5.89 km", "capacity": "150,000", "operator": "Test Operator Ltd",
                     "website": "example.org"}
    air = wc.facts_for("airports", claims, labels)
    assert [f["key"] for f in air] == ["codes", "opened", "altitude", "operator", "website"]
    assert air[0]["value"] == "LHR · EGLL" and air[2]["value"] == "25 m" and air[4]["href"] == "https://www.example.org/"
    assert wc.facts_for("garages", {}, labels) == []


def test_about_source_and_import_keeps_counters_and_hidden():
    from services.landmarks import doc_from_row, import_landmarks
    assert doc_from_row(ROWS[0])["about_source"] == "wikipedia"
    assert doc_from_row(ROWS[1])["about_source"] == "generated"
    cur = doc_from_row(ROWS[3])
    assert cur["about_source"] == "reason" and cur["about"].startswith("A curated reason")
    DB.landmarks.update_one({"id": "lm_QP28D"}, {"$set": {"heart_count": 7, "hidden": True}})
    tmp = ROOT / "test_reports" / "p28_reimport.jsonl"
    tmp.parent.mkdir(exist_ok=True)
    tmp.write_text(json.dumps(ROWS[3]) + "\n")
    run_app_coro(lambda: import_landmarks(tmp))
    d = DB.landmarks.find_one({"id": "lm_QP28D"})
    assert d["heart_count"] == 7 and d["hidden"] is True, "re-import never touches counters or the hidden flag"
    DB.landmarks.update_one({"id": "lm_QP28D"}, {"$set": {"heart_count": 0}, "$unset": {"hidden": ""}})
    tmp.unlink()


def test_info_page_about_credit_and_facts_presence_and_absence():
    a = _http.get(f"{API}/landmarks/lm_QP28A").json()
    assert a["about_source"] == "wikipedia" and a["about"].startswith("The Zebra Test Ring")
    assert [f["key"] for f in a["facts"]] == ["opened", "length", "website"]
    b = _http.get(f"{API}/landmarks/lm_QP28B").json()
    assert b["about_source"] == "generated" and b["facts"] == [] and b["about"]
    assert "name_words" not in a


# ---------- Encyclopedia library (REQ-346/357) ----------

def _lib(**params):
    return [i["id"] for i in _http.get(f"{API}/landmarks", params={"limit": 48, **params}).json()["items"]]


def test_library_search_is_start_of_word_and_combines_with_filters():
    assert "lm_QP28A" in _lib(q="zeb", sort="name")
    assert "lm_QP28A" in _lib(q="test ri", sort="name"), "every typed word starts a stored word"
    assert "lm_QP28A" not in _lib(q="ebra", sort="name"), "no mid-word matches"
    assert _lib(q="zebra", category="race_tracks", country="Zedland", sort="name") == ["lm_QP28A"]
    assert _lib(q="zebra", category="garages", sort="name") == []
    assert _lib(q="xylo", country="Zedland", sort="name") == []
    assert _lib(q="xylo", country="Ypsiland|Zedland", sort="name") == ["lm_QP28C"]
    names = [i["name"] for i in _http.get(f"{API}/landmarks", params={"country": "Zedland", "sort": "name"}).json()["items"]]
    assert names == sorted(names)
    near = _lib(country="Zedland|Ypsiland", sort="nearest", lat=-50.049, lng=100.0)
    assert near[0] == "lm_QP28C"
    countries = {c["name"] for c in _http.get(f"{API}/landmarks/countries", params={"scope": "library"}).json()["countries"]}
    assert {"Zedland", "Ypsiland"} <= countries


# ---------- Community check-ins feed (REQ-347/357) ----------

def _feed(**params):
    return _http.get(f"{API}/landmarks/checkins", params={"limit": 48, "country": "Zedland|Ypsiland", **params}).json()["items"]


def test_checkins_feed_one_card_per_landmark_newest_by_latest_checkin(visits):
    items = _feed()
    assert [i["id"] for i in items] == ["lm_QP28A", "lm_QP28C", "lm_QP28B"], "one card each, latest check-in first"
    a = items[0]
    assert a["checkin_count"] == 2 and a["heart_count"] == 2 and a["city"] == "Zedville" and a["last_checkin_at"]
    assert not {"user_id", "user_name", "checked_in_at", "lat", "photo"} & set(a), "landmark cards, no member fields"
    assert "lm_QP28D" not in {i["id"] for i in _feed()}, "landmarks without check-ins stay out"


def test_checkins_feed_photo_prefers_newest_public_member_photo(visits):
    lid, base = "lm_QP28A", {"landmark_id": "lm_QP28A", "user_name": "x", "p28": True}
    DB.landmark_photos.insert_many([
        {**base, "id": "p28-pub", "user_id": "u1", "user_private": False, "image": "/pub.jpg", "created_at": "2026-01-02"},
        {**base, "id": "p28-old", "user_id": "u1", "user_private": False, "image": "/old.jpg", "created_at": "2026-01-01"},
        {**base, "id": "p28-priv", "user_id": "u2", "user_private": True, "image": "/priv.jpg", "created_at": "2026-01-03"}])
    try:
        assert next(i for i in _feed() if i["id"] == lid)["thumb"] == "/pub.jpg"
        DB.landmark_photos.delete_many({"id": {"$in": ["p28-pub", "p28-old"]}})
        assert next(i for i in _feed() if i["id"] == lid)["thumb"] != "/priv.jpg", "private members' photos never show"
    finally:
        DB.landmark_photos.delete_many({"p28": True})


def test_checkins_feed_sorts_and_filters(visits):
    lids = lambda **kw: [i["id"] for i in _feed(**kw)]  # noqa: E731
    assert lids(sort="oldest") == ["lm_QP28B", "lm_QP28C", "lm_QP28A"], "by latest check-in, oldest first"
    assert lids(sort="name") == ["lm_QP28C", "lm_QP28B", "lm_QP28A"], "A–Z by landmark name"
    assert lids(sort="loved") == ["lm_QP28A", "lm_QP28C", "lm_QP28B"], "landmark hearts (2, 1, 0)"
    assert lids(sort="visited")[0] == "lm_QP28A", "landmark check-in counts"
    near = _feed(sort="nearest", lat=-50.049, lng=100.0)
    assert near[0]["id"] == "lm_QP28C" and near[0]["distance_km"] < 1, "the landmark's position"
    assert lids(category="garages") == ["lm_QP28B"]
    assert lids(country="Ypsiland") == ["lm_QP28C"]
    assert lids(q="yak") == ["lm_QP28B"]
    assert lids(q="yak", category="race_tracks") == []
    countries = {c["name"] for c in _http.get(f"{API}/landmarks/countries", params={"scope": "checkins"}).json()["countries"]}
    assert {"Zedland", "Ypsiland"} <= countries, "country options come from landmarks with check-ins"
    assert _http.get(f"{API}/landmarks/checkins", params={"sort": "nearest"}).status_code == 400


# ---------- Garage passport (REQ-357) ----------

def test_garage_passport_search_filters_and_sorts(visits):
    s = visits["a"]
    get = lambda **kw: s.get(f"{API}/landmarks/passport", params=kw).json()  # noqa: E731
    full = get()
    assert full["totals"]["stamps"] == 3 and set(full["countries"]) >= {"Zedland", "Ypsiland"}
    assert [x["landmark_id"] for x in full["stamps"]] == ["lm_QP28C", "lm_QP28B", "lm_QP28A"], "newest first"
    assert [x["landmark_id"] for x in get(sort="oldest")["stamps"]][0] == "lm_QP28A"
    assert [x["name"] for x in get(sort="name")["stamps"]] == ["Xylo Pass Airfield", "Yak Valley Garage", "Zebra Test Ring"]
    assert [x["landmark_id"] for x in get(sort="nearest", lat=-50.0, lng=100.0)["stamps"]][0] == "lm_QP28A"
    f = get(q="zeb", category="race_tracks", country="Zedland")
    assert [x["landmark_id"] for x in f["stamps"]] == ["lm_QP28A"] and f["totals"]["stamps"] == 3, "totals cover the whole passport"
    assert get(country="Ypsiland")["stamps"][0]["landmark_id"] == "lm_QP28C"


# ---------- Admin hide / restore (REQ-352–355) ----------

def _map_ids():
    box = {"w": 99.9, "e": 100.1, "s": -50.1, "n": -49.9, "zoom": 18, "layers": "landmarks"}
    return {p["id"] for p in _http.get(f"{API}/map/view", params=box).json()["pins"]["landmarks"]}


def test_hide_and_restore_everywhere(visits):
    admin, a, other = login_session(*ADMIN), visits["a"], _member()
    lid = "lm_QP28A"
    assert other.post(f"{API}/admin/landmarks/{lid}/hide").status_code == 403, "admin only"
    before_user = DB.users.find_one({"user_id": a.user_id}, {"_id": 0, "xp": 1, "earned_badges": 1, "landmark_stamps": 1})
    before_lm = DB.landmarks.find_one({"id": lid}, {"_id": 0, "heart_count": 1, "checkin_count": 1})
    counts_before = _http.get(f"{API}/landmarks/counts").json().get("race_tracks", 0)
    assert lid in _map_ids()

    assert admin.post(f"{API}/admin/landmarks/{lid}/hide").json() == {"id": lid, "hidden": True}
    assert _http.get(f"{API}/landmarks/{lid}").status_code == 404
    assert a.get(f"{API}/landmarks/{lid}/photos").status_code == 404
    assert admin.get(f"{API}/landmarks/{lid}").json()["hidden"] is True
    assert lid not in _lib(q="zebra", sort="name") and lid not in _lib(country="Zedland", sort="nearest", lat=-50.0, lng=100.0)
    assert _http.get(f"{API}/landmarks/counts").json().get("race_tracks", 0) == counts_before - 1
    assert lid not in {i["id"] for i in _feed()} and lid not in {i["id"] for i in _feed(q="zebra")}
    assert lid not in _map_ids()
    assert lid in {i["id"] for i in admin.get(f"{API}/admin/landmarks/hidden").json()["items"]}
    r = other.post(f"{API}/landmarks/{lid}/checkin", json={"lat": -50.0, "lng": 100.0, "accuracy": 5})
    assert r.status_code == 403, "hidden landmarks refuse check-ins"
    assert other.post(f"{API}/community/react", json={"target_type": "landmark", "target_id": lid, "reaction": "heart"}).status_code == 404
    stamp = next(x for x in a.get(f"{API}/landmarks/passport").json()["stamps"] if x["landmark_id"] == lid)
    assert stamp["removed"] is True and stamp["can_open"] is False and stamp["name"] == "Zebra Test Ring"

    async def recompute():
        from services.gamification import apply_badges
        from core.db import db
        return await apply_badges(await db.users.find_one({"user_id": a.user_id}, {"_id": 0}))
    run_app_coro(recompute)
    after_user = DB.users.find_one({"user_id": a.user_id}, {"_id": 0, "xp": 1, "earned_badges": 1, "landmark_stamps": 1})
    assert after_user == before_user, "members keep stamp XP and badges"

    assert admin.post(f"{API}/admin/landmarks/{lid}/restore").json() == {"id": lid, "hidden": False}
    assert _http.get(f"{API}/landmarks/{lid}").status_code == 200
    assert lid in _lib(q="zebra", sort="name") and lid in _map_ids()
    assert lid in {i["id"] for i in _feed()}
    assert DB.landmarks.find_one({"id": lid}, {"_id": 0, "heart_count": 1, "checkin_count": 1}) == before_lm, "counts intact"
    assert not next(x for x in a.get(f"{API}/landmarks/passport").json()["stamps"] if x["landmark_id"] == lid)["removed"]


def test_collection_targets_drop_hidden_unless_stamped():
    col = badges.COLLECTIONS["space"]
    hidden = [col[0]]
    stamps = [{"landmark_id": x} for x in col[1:]]
    assert "lm_col_space" in badges.landmark_badges(stamps, hidden), "the hidden one leaves the target"
    assert "lm_col_space" not in badges.landmark_badges(stamps, [])
    p = badges.landmark_progress(stamps, hidden)["lm_col_space"]
    assert p == {"current": len(col) - 1, "target": len(col) - 1}
    mine = [{"landmark_id": col[0]}]
    assert badges.landmark_progress(mine, hidden)["lm_col_space"]["target"] == len(col), "still counted once stamped"
    assert "lm_col_space" not in badges.landmark_badges([], col), "an all-hidden collection is never awarded for nothing"


# ---------- Hall of Fame (REQ-356) ----------

def test_hall_of_fame_ranks_landmarks_on_the_discover_call_only():
    DB.landmarks.update_one({"id": "lm_QP28B"}, {"$set": {"heart_count": 99999}})
    try:
        top = _http.get(f"{API}/community/top-hearts", params={"limit": 11, "events": "true"}).json()
        assert top[0]["kind"] == "landmark" and top[0]["id"] == "lm_QP28B" and top[0]["label"] == "Yak Valley Garage"
        plain = _http.get(f"{API}/community/top-hearts", params={"limit": 11}).json()
        assert all(t["kind"] in ("vehicle", "route") for t in plain), "crowns/spotlight keep vehicles and routes"
    finally:
        DB.landmarks.update_one({"id": "lm_QP28B"}, {"$set": {"heart_count": 0}})


# ---------- indexes (PRD §4 SCALABILITY) and entry point (REQ-348) ----------

def _plan_stages(plan):
    out, todo = [], [plan]
    while todo:
        p = todo.pop()
        if isinstance(p, dict):
            if "stage" in p:
                out.append(p["stage"])
            todo.extend(p.values())
        elif isinstance(p, list):
            todo.extend(p)
    return out


def test_queries_are_index_backed():
    import re
    words = {"name_words": {"$all": [re.compile("^zeb")]}}
    lib = DB.landmarks.find({"hidden": {"$ne": True}, **words}).sort([("name", 1), ("id", 1)]).limit(24).explain()
    feed = DB.landmarks.find({"hidden": {"$ne": True}, "last_checkin_at": {"$gt": ""}, "category": {"$in": ["garages"]}}).sort(
        [("last_checkin_at", -1), ("id", 1)]).limit(24).explain()
    loved = DB.landmarks.find({"hidden": {"$ne": True}, "last_checkin_at": {"$gt": ""}}).sort(
        [("heart_count", -1), ("id", 1)]).limit(24).explain()
    for ex in (lib, feed, loved):
        stages = _plan_stages(ex["queryPlanner"]["winningPlan"])
        assert "COLLSCAN" not in stages and "IXSCAN" in stages, stages


def test_suggest_a_landmark_only_in_the_new_menu():
    src = ROOT / "frontend" / "src"
    hits = sorted(str(p.relative_to(src)) for p in src.rglob("*.js*") if "/landmarks/suggest" in p.read_text())
    assert hits == ["App.js", "components/CreateMenu.jsx"], hits
