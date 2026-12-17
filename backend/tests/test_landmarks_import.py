"""Phase 24 landmarks import: parsing, dedupe, sample picking and the retry / incomplete path.
Mocked HTTP only: no network calls."""
import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "landmarks"))
import wikidata_import as wi  # noqa: E402


def _b(qid, lat, lng, sl=3, label=None, country="Q183", country_label="Germany", img=None, enwiki=None):
    row = {"item": {"value": f"http://www.wikidata.org/entity/{qid}"},
           "coord": {"value": f"Point({lng} {lat})"}, "sl": {"value": str(sl)},
           "itemLabel": {"value": label or qid}, "country": {"value": f"http://www.wikidata.org/entity/{country}"},
           "countryLabel": {"value": country_label}}
    if img:
        row["img"] = {"value": f"http://commons.wikimedia.org/wiki/Special:FilePath/{img}"}
    if enwiki:
        row["enwiki"] = {"value": enwiki}
    return row


def test_parse_rows_dedupes_and_reads_fields():
    rows = [
        _b("Q1", 50.33, 6.94, sl=40, label="Nürburgring", img="N%C3%BCrburgring_aerial.jpg",
           enwiki="https://en.wikipedia.org/wiki/N%C3%BCrburgring"),
        _b("Q1", 50.0, 6.0, sl=40, label="Nürburgring", country="Q39"),  # second country/coord row: ignored
        _b("Q2", 0, 0, sl=1),  # no label -> falls back to the qid
        {"item": {"value": "http://www.wikidata.org/entity/Q3"}, "coord": {"value": "not a point"}},
        _b("Q4", 95, 10),  # invalid latitude
    ]
    out = wi.parse_rows(rows, "race_tracks", "motorsport racing track")
    assert [c["qid"] for c in out] == ["Q1", "Q2"]
    n = out[0]
    assert (n["lat"], n["lng"], n["country"], n["sitelinks"]) == (50.33, 6.94, "Germany", 40)
    assert n["image"] == "Nürburgring aerial.jpg" and n["enwiki"].endswith("N%C3%BCrburgring")
    assert out[1]["label"] == "Q2" and out[1]["label_missing"]


def test_cross_category_and_200m_near_duplicates():
    a = {"qid": "Q1", "category": "space", "lat": 28.5729, "lng": -80.6490, "label": "Pad A"}
    b = {"qid": "Q2", "category": "space", "lat": 28.5740, "lng": -80.6490, "label": "Pad B"}  # ~122 m
    c = {"qid": "Q3", "category": "space", "lat": 28.5800, "lng": -80.6490, "label": "Far"}  # ~790 m
    d = {**a, "category": "transport_museums"}
    pairs = wi.near_duplicates([a, b, c, d])
    assert [(x["qid"], y["qid"]) for x, y in pairs] == [("Q1", "Q2")]
    assert wi.cross_category([a, b, d]) == {"Q1": ["space", "transport_museums"]}


def test_cutoff_and_samples_spread_countries():
    assert wi.recommend_cutoff({1: 900, 3: 500, 5: 350}) == 5
    assert wi.recommend_cutoff({1: 900, 3: 150, 5: 90}) == 3
    assert wi.recommend_cutoff({1: 40, 3: 10, 5: 2}) == 1
    cands = [{"qid": f"Q{i}", "sitelinks": 100 - i, "country": "Japan" if i < 6 else f"C{i}"} for i in range(20)]
    s = wi.pick_samples(cands, 3)
    assert len(s) == 10 and sum(1 for c in s if c["country"] == "Japan") == 2


def test_credit_usable():
    ok = {"Artist": {"value": "<a href='x'>Jane Doe</a>"}, "LicenseShortName": {"value": "CC BY-SA 4.0"}}
    pd = {"LicenseShortName": {"value": "Public domain"}}
    bad = {"Artist": {"value": "Someone"}, "LicenseShortName": {"value": "Fair use"}}
    anon = {"LicenseShortName": {"value": "CC BY 2.0"}}
    assert wi.credit_usable(ok)[:2] == (True, "Jane Doe")
    assert wi.credit_usable(pd)[0] and not wi.credit_usable(bad)[0] and not wi.credit_usable(anon)[0]


class _Resp:
    def __init__(self, status, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}

    def json(self):
        return self._body


class _Session:
    def __init__(self, script):
        self.script, self.calls = list(script), []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, headers))
        step = self.script.pop(0) if self.script else requests.Timeout("timed out")
        if isinstance(step, Exception):
            raise step
        return step


def test_retry_with_backoff_then_success_and_user_agent():
    sleeps = []
    sess = _Session([_Resp(429, headers={"Retry-After": "3"}), requests.Timeout("t"), _Resp(200, {"ok": 1})])
    f = wi.Fetcher("https://example.com/contact", gap=0, session=sess, sleep=sleeps.append)
    assert f.get_json("u", {}) == {"ok": 1}
    assert len(sess.calls) == 3 and sleeps == [3.0, 4.0], "Retry-After honoured, then exponential back-off"
    assert "ArtGarageLandmarksTest" in sess.calls[0][1]["User-Agent"] and "example.com" in sess.calls[0][1]["User-Agent"]


def test_timed_out_category_is_marked_incomplete_not_crashing(monkeypatch):
    """JRN-240: every call times out -> retries, then the category is incomplete and the run continues."""
    count_ok = {"results": {"bindings": [{"n": {"value": "2"}}]}}
    rows_ok = {"results": {"bindings": [_b("Q9", 1, 1, sl=6, label="Ok Track")]}}

    class Router:
        calls = 0

        def get(self, url, params=None, headers=None, timeout=None):
            Router.calls += 1
            q = (params or {}).get("query", "")
            if "Q830528" in q:  # the velodrome class always times out
                raise requests.Timeout("timed out")
            return _Resp(200, count_ok if "COUNT" in q else rows_ok)

    f = wi.Fetcher("c", gap=0, retries=2, session=Router(), sleep=lambda s: None)
    cat = {"key": "cycling", "name": "Velodromes", "classes": [("Q830528", "velodrome"), ("Q2116321", "rail trail")]}
    cands, failed, with_coords = wi.fetch_category(f, cat)
    assert failed and "velodrome" in failed[0] and "Timeout" in failed[0]
    assert [c["qid"] for c in cands] == ["Q9"] and with_coords == 2, "the other class still loads"
    assert Router.calls == 3 + 2, "3 tries for the failing class, then the next class"


def test_band_falls_back_to_longitude_slices():
    seen = []

    class S:
        def get(self, url, params=None, headers=None, timeout=None):
            q = params["query"]
            seen.append("geof:longitude" in q)
            if "geof:longitude" not in q:
                raise requests.ConnectionError("ended prematurely")
            return _Resp(200, {"results": {"bindings": []}})

    f = wi.Fetcher("c", gap=0, session=S(), sleep=lambda s: None)
    out = wi._band_results(f, "Q133056", False, (1, 2))
    assert len(out) == 8 and seen[:2] == [False, False] and all(seen[2:])


def test_summary_renders_for_incomplete_run():
    import summary_text
    stats = {}
    for cat in wi.CATEGORIES:
        stats[cat["key"]] = {"name": cat["name"], "with_coords": 0, "counts": {1: 0, 3: 0, 5: 0},
                             "incomplete": cat["key"] == "cycling", "failed": ["velodrome (Q830528): Timeout"],
                             "recommended_cutoff": 1, "cutoff_label": "1+", "starting_size": 0, "with_image": 0, "photo_sampled": 0,
                             "photo_checked": 0, "photo_usable": 0, "top_countries": [], "continents": {},
                             "with_enwiki": 0, "classes": {}, "suspect": [], "samples": [], "photo_examples": []}
    md = summary_text.render([], stats, {}, [], 61, wi.CATEGORIES, wi.CUTOFFS, wi.pct, wi._link)
    assert "Incomplete categories:** Velodromes & Cycling Landmarks" in md
    assert "velodrome (Q830528): Timeout" in md


@pytest.mark.parametrize("wkt,expected", [("Point(-0.1 51.5)", (51.5, -0.1)), ("Point(181 0)", None), (None, None)])
def test_parse_point(wkt, expected):
    assert wi.parse_point(wkt) == expected


# ---------- Phase 24b finalize ----------

def _c(qid, cat, sl=6, cls="x", lat=10.0, lng=10.0, heritage=False):
    return {"qid": qid, "category": cat, "sitelinks": sl, "class": cls, "lat": lat, "lng": lng,
            "heritage": heritage, "label": qid, "country": "X"}


def test_final_cutoffs_and_checkin_ranges():
    import finalize as fz
    iata = {"Q1"}
    assert fz.selected(_c("Q1", "airports", sl=20), iata) and not fz.selected(_c("Q2", "airports", sl=90), iata)
    assert fz.selected(_c("Q3", "garages", sl=1, heritage=True), iata) and not fz.selected(_c("Q4", "garages", sl=2), iata)
    assert not fz.selected(_c("Q5", "roads_passes", sl=4), iata) and fz.selected(_c("Q6", "space", sl=3), iata)
    assert fz.checkin_for("roads_passes", "mountain pass") == {"mode": "point", "radius_m": 500}
    assert fz.checkin_for("heritage_rail", "heritage railway") == {"mode": "waypoints", "radius_m": 300}
    assert fz.checkin_for("space", "space center")["radius_m"] == 1000 and fz.checkin_for("space", "spaceport")["radius_m"] == 5000


def test_final_merge_cross_category_and_200m():
    import finalize as fz
    rows = [_c("Q1", "transport_museums", sl=50), _c("Q1", "garages", sl=50),
            _c("Q2", "space", sl=30, lat=28.5729, lng=-80.649), _c("Q3", "space", sl=10, lat=28.5740, lng=-80.649)]
    out, merged = fz.merge(rows)
    by = {c["qid"]: c for c in out}
    assert by["Q1"]["category"] == "garages" and by["Q1"]["categories"] == ["garages", "transport_museums"]
    assert "Q3" not in by and merged == 1 and by["Q2"]["merged"] == [{"qid": "Q3", "label": "Q3"}]


def test_finalize_never_calls_nominatim():
    src = (Path(wi.__file__).parent / "finalize.py").read_text().lower()
    assert "nominatim(" not in src and "routes import geo" not in src


def test_curated_match_needs_the_landmark_not_a_neighbour():
    import finalize as fz
    e = {"name": "Woodward Avenue", "city": "Royal Oak"}
    assert fz.names_match(e, "Woodward Avenue") and not fz.names_match(e, "Royal Oak station (Michigan)")
    e = {"name": "Volkswagen Wolfsburg plant", "city": "Wolfsburg"}
    assert not fz.names_match(e, "Wolfsburg"), "the town's own article doesn't verify the landmark"
    assert fz.names_match({"name": "Château Saint Jean", "city": "Molsheim"}, "Chateau Saint-Jean")
    assert not fz.names_match({"name": "Porsche Experience Centre Silverstone", "city": "Silverstone"}, "Silverstone Circuit")
    assert fz.names_match({"name": "Harley-Davidson Juneau Avenue", "city": "Milwaukee"},
                          "Harley-Davidson Motorcycle Factory Building")


class _FakeWD:
    def __init__(self, entities, countries):
        self.entities, self.countries = entities, countries

    def get_json(self, url, params):
        if params["action"] == "wbsearchentities":
            return {"search": [{"id": q} for q in self.entities]}
        if params["props"] == "labels":
            return {"entities": {q: {"labels": {"en": {"value": self.countries[q]}}} for q in params["ids"].split("|")}}
        return {"entities": {q: self.entities[q] for q in params["ids"].split("|")}}


def _ent(label, lat, lng, p31="Q1", country="QUS", aliases=()):
    snak = lambda v: {"mainsnak": {"datavalue": {"value": v}}}  # noqa: E731
    return {"labels": {"en": {"value": label}}, "aliases": {"en": [{"value": a} for a in aliases]}, "sitelinks": {},
            "claims": {"P31": [snak({"id": p31})], "P17": [snak({"id": country})],
                       "P625": [snak({"latitude": lat, "longitude": lng})]}}


def test_recheck_uses_wikidata_coords_and_sanity_checks():
    import finalize as fz
    e = {"name": "Kingdom Trails", "city": "East Burke", "country": "United States", "claimed": (44.588, -71.947)}
    countries = {"QUS": "United States of America", "QCA": "Canada"}
    hit = fz.wikidata_recheck(_FakeWD({"Q9": _ent("Kingdom Trails", 44.62, -71.90)}, countries), e)
    assert hit and hit["lat"] == 44.62 and hit["source"] == "wikidata (re-check)", "no 2 km limit, Wikidata's coords"
    assert not fz.wikidata_recheck(_FakeWD({"Q9": _ent("Kingdom Trails", 44.62, -71.90, country="QCA")}, countries), e)
    assert not fz.wikidata_recheck(_FakeWD({"Q9": _ent("Kingdom Trails", 43.0, -72.4)}, countries), e), "over 50 km"
    assert not fz.wikidata_recheck(_FakeWD({"Q9": _ent("Kingdom Trails", 44.62, -71.90, p31="Q476028")}, countries), e)
    assert not fz.wikidata_recheck(_FakeWD({"Q9": _ent("Kingdom Trails Bianco", 44.62, -71.90)}, countries), e)
    assert fz.wikidata_recheck(_FakeWD({"Q9": _ent("KT", 44.62, -71.90, aliases=["Kingdom Trails"])}, countries), e)


def test_owner_drops_and_category_rename():
    import finalize as fz
    assert {"Harrods", "Casino de Monte-Carlo", "Ferrari World", "Ferrari Land", "Cars Land",
            "Mammoth Mountain", "Thredbo"} <= fz.DROP
    assert {c["key"]: c["name"] for c in wi.CATEGORIES}["garages"] == "Historic Garages & Factories"
