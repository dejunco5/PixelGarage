#!/usr/bin/env python3
"""Phase 24b: build the final landmark staging set from candidates.jsonl with the owner's cut-offs, clean
Marinas & Harbours, add check-in ranges and line waypoints, dedupe, fill missing/disputed countries, and
verify the curated lists (Wikidata / Wikipedia only, never Nominatim). Local files only (no app/DB changes):
  backend/data/landmarks/final_set.jsonl, curated.jsonl, final_stats.json
  test_reports/phase24/curated_review.md
"""
import asyncio
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import curated_data  # noqa: E402
import wikidata_import as wi  # noqa: E402

DATA = wi.OUT_DIR
REVIEW = wi.ROOT / "test_reports" / "phase24" / "curated_review.md"
WD_API = "https://www.wikidata.org/w/api.php"
NAMES = {c["key"]: c["name"] for c in wi.CATEGORIES}
# When one item sits in several categories, the most specific one is its primary category.
PRIORITY = ["offroad", "space", "cycling", "garages", "car_culture", "heritage_rail", "transport_museums",
            "race_tracks", "roads_passes", "marinas_harbours", "airports"]
LINE_CLASSES = {"scenic route", "historic road", "National Scenic Byway", "heritage railway", "rack railway", "rail trail"}
ACCURACY_CAP_M = 100  # the member's GPS accuracy is added to the radius, up to this much


def selected(c, iata):
    k, sl = c["category"], c["sitelinks"]
    rule = {
        "race_tracks": sl >= 5, "roads_passes": sl >= 5, "car_culture": sl >= 1, "transport_museums": sl >= 5,
        "garages": c["heritage"] or sl >= 3, "airports": c["qid"] in iata and sl >= 20,
        "marinas_harbours": sl >= 5, "heritage_rail": sl >= 5, "space": sl >= 3, "cycling": sl >= 3,
        "offroad": sl >= 1,
    }
    return rule[k]


def checkin_for(category, cls):
    """Approved check-in ranges (radius in metres around the point, or around each waypoint for lines)."""
    if cls in LINE_CLASSES:
        return {"mode": "waypoints", "radius_m": 300}
    radius = {
        "race_tracks": 1500, "car_culture": 250, "garages": 200, "transport_museums": 300, "airports": 3000,
        "marinas_harbours": 1000, "heritage_rail": 300, "cycling": 300, "offroad": 1000,
        "roads_passes": 500,  # mountain passes: around the summit point
        "space": 1000 if cls == "space center" else 5000,
    }[category]
    return {"mode": "point", "radius_m": radius}


def _chunks(xs, n):
    xs = list(xs)
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def sparql(f, q):
    return f.get_json(wi.SPARQL, {"query": q, "format": "json"})["results"]["bindings"]


def instance_of(f, qids, cls):
    out = set()
    for ch in _chunks(qids, 200):
        vals = " ".join(f"wd:{q}" for q in ch)
        for r in sparql(f, f"SELECT DISTINCT ?i WHERE {{ VALUES ?i {{ {vals} }} ?i wdt:P31/wdt:P279* wd:{cls} . }}"):
            out.add(r["i"]["value"].rsplit("/", 1)[-1])
    return out


def iata_airports(f):
    rows = sparql(f, """SELECT DISTINCT ?i WHERE { ?i wdt:P31/wdt:P279* wd:Q1248784 ; wdt:P238 [] ;
      wikibase:sitelinks ?sl . FILTER(?sl >= 20) }""")
    return {r["i"]["value"].rsplit("/", 1)[-1] for r in rows}


def line_waypoints(f, qids):
    """qid -> ordered distinct points from start (P1427), own coordinates (P625), termini (P559), end (P1444)."""
    out = defaultdict(list)
    for ch in _chunks(qids, 120):
        vals = " ".join(f"wd:{q}" for q in ch)
        rows = sparql(f, f"""SELECT ?i ?sc ?c ?tc ?ec WHERE {{ VALUES ?i {{ {vals} }}
          OPTIONAL {{ ?i wdt:P1427 ?s . ?s wdt:P625 ?sc }} OPTIONAL {{ ?i wdt:P625 ?c }}
          OPTIONAL {{ ?i wdt:P559 ?t . ?t wdt:P625 ?tc }} OPTIONAL {{ ?i wdt:P1444 ?e . ?e wdt:P625 ?ec }} }}""")
        for r in rows:
            q = r["i"]["value"].rsplit("/", 1)[-1]
            for key, role in (("sc", "start"), ("c", "point"), ("tc", "terminus"), ("ec", "end")):
                pt = wi.parse_point((r.get(key) or {}).get("value"))
                if pt and all(wi.haversine_m(pt, (p["lat"], p["lng"])) > 250 for p in out[q]):
                    out[q].append({"lat": round(pt[0], 6), "lng": round(pt[1], 6), "role": role})
    return out


def multi_country(f, qids):
    out = set()
    for ch in _chunks(qids, 250):
        vals = " ".join(f"wd:{q}" for q in ch)
        rows = sparql(f, f"""SELECT ?i (COUNT(DISTINCT ?c) AS ?n) WHERE {{ VALUES ?i {{ {vals} }} ?i wdt:P17 ?c }}
          GROUP BY ?i HAVING(?n > 1)""")
        out |= {r["i"]["value"].rsplit("/", 1)[-1] for r in rows}
    return out


CACHE = Path("/tmp/landmarks_finalize_cache.json")


def _cache():
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def reverse_countries(f, points):
    """Country from coordinates: the country (P17) of the nearest Wikidata place (CC0, no OSM data)."""
    cache = _cache()
    out = {k: cache[f"cc:{k}"] for k in points if f"cc:{k}" in cache}
    points = {k: v for k, v in points.items() if k not in out}
    print(f"deriving {len(points)} countries from coordinates", flush=True)
    for key, (lat, lng) in points.items():
        for radius in (25, 150):
            q = f"""SELECT ?cLabel ?dist WHERE {{ SERVICE wikibase:around {{ ?p wdt:P625 ?loc .
              bd:serviceParam wikibase:center "Point({lng} {lat})"^^geo:wktLiteral .
              bd:serviceParam wikibase:radius "{radius}" . bd:serviceParam wikibase:distance ?dist . }}
              ?p wdt:P17 ?c . FILTER NOT EXISTS {{ ?p wdt:P17 ?c2 . FILTER(?c2 != ?c) }}
              SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }} ORDER BY ?dist LIMIT 1"""
            try:
                rows = sparql(f, q)
            except wi.FetchError:
                rows = []
            if rows:
                out[key] = rows[0]["cLabel"]["value"]
                break
    cache.update({f"cc:{k}": v for k, v in out.items()})
    CACHE.write_text(json.dumps(cache))
    return out


# ---------- curated verification ----------

GENERIC = set("""plant factory works park area trail trails forest centre center museum the of and state recreation vehicular
national bike mountain off road drive in cafe café motel store building house company motor motors automobile
harbour harbor marina yacht port beach dunes dune sand lake mount de di la le du del parking theatre theater""".split())


def _tokens(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return {w for w in "".join(ch if ch.isalnum() else " " for ch in t).split() if len(w) >= 3}


def names_match(entry, label):
    """The matched item/article must share a distinctive word with the curated name, and must not just be
    the town's own article (that would confirm the place, not the landmark)."""
    if not label or _tokens(label) == _tokens(entry["city"]):
        return False
    name = _tokens(entry["name"])
    want = (name - GENERIC - _tokens(entry["city"])) or (name - GENERIC) or name
    return len(want & _tokens(label)) >= min(2, len(want))


def wikidata_match(f, e):
    res = f.get_json(WD_API, {"action": "wbsearchentities", "search": e["name"], "language": "en",
                              "limit": 7, "format": "json", "type": "item"})
    ids = [x["id"] for x in res.get("search", [])]
    if not ids:
        return None
    ents = f.get_json(WD_API, {"action": "wbgetentities", "ids": "|".join(ids), "props": "claims|sitelinks|labels",
                               "languages": "en", "format": "json"}).get("entities", {})
    best = None
    for qid in ids:
        ent = ents.get(qid) or {}
        claims = ent.get("claims") or {}
        # The item's own coordinates, or (companies, workshops) the coordinates on its headquarters statement.
        values = [((cl.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {} for cl in claims.get("P625", [])]
        values += [(q.get("datavalue") or {}).get("value") or {} for cl in claims.get("P159", [])
                   for q in (cl.get("qualifiers") or {}).get("P625", [])]
        label = ((ent.get("labels") or {}).get("en") or {}).get("value")
        if not names_match(e, label):
            continue
        for v in values:
            if "latitude" not in v:
                continue
            d = wi.haversine_m(e["claimed"], (v["latitude"], v["longitude"]))
            if d <= 2000 and (best is None or d < best["distance_m"]):
                enwiki = (ent.get("sitelinks") or {}).get("enwiki", {}).get("title")
                best = {"source": "wikidata", "qid": qid, "title": label, "lat": round(v["latitude"], 6), "lng": round(v["longitude"], 6),
                        "distance_m": round(d), "sitelinks": len(ent.get("sitelinks") or {}),
                        "enwiki": f"https://en.wikipedia.org/wiki/{enwiki.replace(' ', '_')}" if enwiki else None}
    return best


# Owner decision (24c): not landmarks for this feature.
DROP = {"Harrods", "Casino de Monte-Carlo", "Ferrari World", "Ferrari Land", "Cars Land", "Mammoth Mountain", "Thredbo"}
# Search hits that can't be a place: humans, films, games, albums, bands, taxa, names, disambiguation pages.
BAD_CLASSES = {"Q5", "Q11424", "Q7889", "Q482994", "Q215380", "Q16521", "Q4167410", "Q101352", "Q202444",
               "Q13406463", "Q5398426", "Q7725634", "Q134556",
               # settlements, a town's own item doesn't confirm the landmark; sports clubs; mountain ranges
               "Q515", "Q3957", "Q532", "Q486972", "Q1093829", "Q15127012", "Q493522", "Q476028", "Q46831", "Q1549591"}
# Same-name items that turned out to be a different place on review.
WRONG_ITEM = {"Q36699346"}  # a different Château Saint-Jean, 28 km from Bugatti's in Molsheim


def _same_name(entry, label):
    """Re-check is stricter on the name, since the 2 km limit is gone: equal apart from generic words."""
    a, b = _tokens(entry["name"]) - GENERIC, _tokens(label) - GENERIC
    return bool(a) and a == b and _tokens(label) != _tokens(entry["city"])


def _country_ok(f, entry, claims):
    ids = [((c.get("mainsnak") or {}).get("datavalue") or {}).get("value", {}).get("id") for c in claims.get("P17", [])]
    ids = [i for i in ids if i]
    if not ids:
        return True
    ents = f.get_json(WD_API, {"action": "wbgetentities", "ids": "|".join(ids), "props": "labels",
                               "languages": "en", "format": "json"}).get("entities", {})
    want = _tokens(entry["country"])
    for ent in ents.values():
        got = _tokens(((ent.get("labels") or {}).get("en") or {}).get("value"))
        if want and got and (want <= got or got <= want):
            return True
    return False


def wikidata_recheck(f, e):
    """Owner decision (24c): a Wikidata label/alias match of a place-like item, using Wikidata's own
    coordinates with no 2 km limit. Sanity checks: same name, a place-like class, the right country, and within
    50 km of the claimed spot (catches same-name items elsewhere in the country)."""
    res = f.get_json(WD_API, {"action": "wbsearchentities", "search": e["name"], "language": "en",
                              "limit": 7, "format": "json", "type": "item"})
    ids = [x["id"] for x in res.get("search", [])]
    if not ids:
        return None
    ents = f.get_json(WD_API, {"action": "wbgetentities", "ids": "|".join(ids), "props": "claims|labels|aliases|sitelinks",
                               "languages": "en", "format": "json"}).get("entities", {})
    for qid in ids:
        ent = ents.get(qid) or {}
        claims = ent.get("claims") or {}
        label = ((ent.get("labels") or {}).get("en") or {}).get("value")
        names = [label] + [a["value"] for a in (ent.get("aliases") or {}).get("en", [])]
        if qid in WRONG_ITEM or not any(_same_name(e, n) for n in names if n):
            continue
        p31 = {((c.get("mainsnak") or {}).get("datavalue") or {}).get("value", {}).get("id") for c in claims.get("P31", [])}
        if p31 & BAD_CLASSES or not _country_ok(f, e, claims):
            continue
        values = [((c.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {} for c in claims.get("P625", [])]
        values += [(q.get("datavalue") or {}).get("value") or {} for c in claims.get("P159", [])
                   for q in (c.get("qualifiers") or {}).get("P625", [])]
        for v in values:
            if "latitude" in v:
                d = wi.haversine_m(e["claimed"], (v["latitude"], v["longitude"]))
                if d <= 50_000:
                    enwiki = (ent.get("sitelinks") or {}).get("enwiki", {}).get("title")
                    return {"source": "wikidata (re-check)", "qid": qid, "title": label, "distance_m": round(d),
                            "lat": round(v["latitude"], 6), "lng": round(v["longitude"], 6),
                            "sitelinks": len(ent.get("sitelinks") or {}),
                            "enwiki": f"https://en.wikipedia.org/wiki/{enwiki.replace(' ', '_')}" if enwiki else None}
    return None


def wikipedia_match(f, e):
    """An English Wikipedia article found by search whose coordinates are within 2 km."""
    pages = []
    for term in (f"{e['name']} {e['city']}", e["name"]):
        res = f.get_json("https://en.wikipedia.org/w/api.php", {
            "action": "query", "format": "json", "generator": "search", "gsrsearch": term,
            "gsrlimit": 5, "prop": "coordinates|pageprops", "ppprop": "wikibase_item"})
        pages += list(((res.get("query") or {}).get("pages") or {}).values())
    best = None
    for page in pages:
        if not names_match(e, page.get("title")):
            continue
        for co in page.get("coordinates") or []:
            d = wi.haversine_m(e["claimed"], (co["lat"], co["lon"]))
            if d <= 2000 and (best is None or d < best["distance_m"]):
                best = {"source": "wikipedia", "qid": (page.get("pageprops") or {}).get("wikibase_item"),
                        "lat": round(co["lat"], 6), "lng": round(co["lon"], 6), "distance_m": round(d),
                        "enwiki": f"https://en.wikipedia.org/wiki/{page['title'].replace(' ', '_')}", "title": page["title"]}
    return best


def verify_curated(f, items):
    # Wikidata, then Wikipedia. Never Nominatim: no bulk geocoding (PRD §4 SCALABILITY).
    cache = _cache()
    for e in items:
        key = f"cv:{e['name']}|{e['city']}"
        if key in cache:
            e["verification"] = cache[key]
            e["status"] = "verified" if cache[key] else "unverified"
            continue
        hit = None
        for match in (wikidata_match, wikipedia_match, wikidata_recheck):
            try:
                hit = hit or match(f, e)
            except wi.FetchError:
                pass
        e["verification"] = hit
        e["status"] = "verified" if hit else "unverified"
        cache[key] = hit
        CACHE.write_text(json.dumps(cache))
        print(f"{e['status']:10} {e['category']:16} {e['name']}", flush=True)


# ---------- dedupe ----------

def merge(rows):
    """One landmark per qid (all its categories, most specific first), then same-category items within
    200 m merge under the one with more sitelinks."""
    by_qid = {}
    for c in rows:
        cur = by_qid.get(c["qid"])
        if cur:
            cur["categories"] = sorted(set(cur["categories"]) | {c["category"]}, key=PRIORITY.index)
            continue
        by_qid[c["qid"]] = {**c, "categories": [c["category"]]}
    items = list(by_qid.values())
    for it in items:
        it["category"] = it["categories"][0]
    dropped, merged_into = set(), {}
    for a, b in sorted(wi.near_duplicates(items), key=lambda p: -max(p[0]["sitelinks"], p[1]["sitelinks"])):
        if a["category"] != b["category"] or a["qid"] in dropped or b["qid"] in dropped:
            continue
        keep, lose = (a, b) if (a["sitelinks"], b["qid"]) >= (b["sitelinks"], a["qid"]) else (b, a)
        dropped.add(lose["qid"])
        merged_into.setdefault(keep["qid"], []).append({"qid": lose["qid"], "label": lose["label"]})
    out = [it for it in items if it["qid"] not in dropped]
    for it in out:
        it["merged"] = merged_into.get(it["qid"], [])
    return out, len(dropped)


async def main():
    f = wi.Fetcher(wi.default_contact(), gap=0.6)
    cands = [json.loads(line) for line in open(DATA / "candidates.jsonl")]
    iata = iata_airports(f)
    sel = [c for c in cands if selected(c, iata)]

    # Marinas & Harbours: no towns/settlements, bays or cargo ports; marinas, historic harbours, naval bases stay.
    mar = [c["qid"] for c in sel if c["category"] == "marinas_harbours"]
    flags = {name: instance_of(f, mar, cls) for name, cls in (
        ("settlement", "Q486972"), ("admin", "Q56061"), ("bay", "Q39594"), ("port", "Q44782"),
        ("marina", "Q721207"), ("harbour", "Q283202"), ("military", "Q245016"))}
    heritage = {c["qid"] for c in sel if c["heritage"]}
    keepers = flags["marina"] | flags["military"] | heritage
    drop_mar = Counter()

    def marina_ok(c):
        q = c["qid"]
        if q in flags["military"]:
            return True
        for reason in ("settlement", "admin"):
            if q in flags[reason]:
                drop_mar[reason] += 1
                return False
        if q in keepers:
            return True
        # Wikidata nests marina < port < harbour < bay, so test from the most specific class up.
        if q in flags["port"]:
            drop_mar["cargo/commercial port"] += 1
            return False
        if q in flags["bay"] and q not in flags["harbour"]:
            drop_mar["bay"] += 1
            return False
        return True
    sel = [c for c in sel if c["category"] != "marinas_harbours" or marina_ok(c)]

    final, merged_n = merge(sel)

    # Waypoints for line-shaped landmarks.
    lines = [c for c in final if c["class"] in LINE_CLASSES]
    wps = line_waypoints(f, [c["qid"] for c in lines])
    for c in final:
        c["checkin"] = {**checkin_for(c["category"], c["class"]), "accuracy_cap_m": ACCURACY_CAP_M}
        if c["class"] in LINE_CLASSES:
            pts = wps.get(c["qid"]) or [{"lat": c["lat"], "lng": c["lng"], "role": "point"}]
            c["waypoints"] = pts
            c["checkin"]["waypoint_status"] = "waypoints" if len(pts) >= 2 else "single point only"

    # Country: fill missing or disputed (several P17 values) from the coordinates.
    disputed = multi_country(f, [c["qid"] for c in final])
    todo = {c["qid"]: (c["lat"], c["lng"]) for c in final if not c.get("country") or c["qid"] in disputed}
    rev = reverse_countries(f, todo)
    for c in final:
        if c["qid"] in todo:
            c["country_source"] = "coordinates"
            c["country_wikidata"] = c.get("country")
            c["country"] = rev.get(c["qid"]) or c.get("country")
        else:
            c["country_source"] = "wikidata"
        c["source"] = "wikidata"

    # Curated lists.
    cur = [e for e in curated_data.entries() if e["name"] not in DROP]
    verify_curated(f, cur)
    qids = {c["qid"]: c for c in final}
    added = 0
    for e in cur:
        v = e["verification"]
        if not v:
            continue
        dup = qids.get(v.get("qid")) or next(
            (c for c in final if c["category"] == e["category"]
             and wi.haversine_m((c["lat"], c["lng"]), (v["lat"], v["lng"])) <= 200), None)
        if dup:
            e["status"] = "verified (already in the Wikidata set)"
            e["duplicate_of"] = dup["qid"]
            continue
        added += 1
        final.append({
            "qid": v.get("qid"), "label": e["name"], "category": e["category"], "categories": [e["category"]],
            "class": "curated", "lat": v["lat"], "lng": v["lng"], "country": e["country"], "country_source": "curated",
            "sitelinks": v.get("sitelinks", 0), "enwiki": v.get("enwiki"), "image": None, "heritage": False,
            "continent": None, "merged": [], "source": f"curated ({v['source']})", "reason": e["reason"],
            "checkin": {**checkin_for(e["category"], "curated"), "accuracy_cap_m": ACCURACY_CAP_M},
        })

    with open(DATA / "final_set.jsonl", "w") as fh:
        for c in sorted(final, key=lambda c: (c["category"], -c["sitelinks"], c["label"])):
            fh.write(json.dumps({k: v for k, v in c.items() if k != "label_missing"}, ensure_ascii=False) + "\n")
    with open(DATA / "curated.jsonl", "w") as fh:
        for e in cur:
            fh.write(json.dumps({**e, "claimed": list(e["claimed"])}, ensure_ascii=False) + "\n")

    per = Counter(c["category"] for c in final)
    per_wd = Counter(c["category"] for c in final if c["source"] == "wikidata")
    stats = {
        "per_category": {k: {"name": NAMES[k], "wikidata": per_wd[k], "curated_added": per[k] - per_wd[k],
                             "total": per[k]} for k in NAMES},
        "total": len(final), "merged_200m": merged_n, "marinas_dropped": dict(drop_mar),
        "lines": {"total": len(lines), "with_waypoints": sum(1 for c in lines if len(c["waypoints"]) >= 2)},
        "lines_by_category": {k: {"total": sum(1 for c in lines if c["category"] == k),
                                  "with_waypoints": sum(1 for c in lines if c["category"] == k and len(c["waypoints"]) >= 2)}
                              for k in ("roads_passes", "heritage_rail", "cycling")},
        "countries_filled": sum(1 for c in final if c.get("country_source") == "coordinates"),
        "disputed": len(disputed & set(todo)),
        "curated": dict(Counter(e["status"] for e in cur)),
        "curated_by_category": {k: dict(Counter(e["status"] for e in cur if e["category"] == k)) for k in curated_data.CURATED},
    }
    (DATA / "final_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False))
    REVIEW.write_text(render_review(cur, stats))
    print(json.dumps(stats, indent=1, ensure_ascii=False))


def render_review(cur, stats):
    L = ["# Curated landmark lists: owner review (Phase 24c)", "",
         "Every entry below was checked against a real source before it can be imported: a Wikidata item, or "
         "failing that an English Wikipedia article, whose coordinates are within 2 km of where we said it is. "
         "Entries that failed that were re-checked by name in Wikidata (owner decision, Phase 24c): the item must "
         "have the same name, a place-like class and the right country, and Wikidata's own coordinates are used "
         "(sanity limit 50 km). The geocoder isn't used. Entries already in the Wikidata set are listed but won't be "
         "added twice. Anything that couldn't be verified is in the separate list at the end and is NOT in the import set.",
         "", "Removed by the owner: " + ", ".join(sorted(DROP)) + ".",
         "", (f"Totals: {stats['curated'].get('verified', 0)} verified and new, "
              f"{stats['curated'].get('verified (already in the Wikidata set)', 0)} verified but already in the Wikidata set, "
              f"{stats['curated'].get('unverified', 0)} unverified."), ""]
    for key in curated_data.CURATED:
        rows = [e for e in cur if e["category"] == key and e["status"] != "unverified"]
        L += [f"## {NAMES[key]} ({len(rows)} verified)", ""]
        for e in rows:
            v = e["verification"]
            src = {"wikidata": f"Wikidata {v.get('qid')}", "wikipedia": f"Wikipedia: {v.get('title')}",
                   "wikidata (re-check)": f"Wikidata {v.get('qid')} (re-check, Wikidata's own coordinates)"}[v["source"]]
            note = " · already in the Wikidata set" if e.get("duplicate_of") else ""
            L.append(f"- **{e['name']}** · {e['city']}, {e['country']} · {e['reason']} _(source: {src}, {v['distance_m']} m{note})_")
        L.append("")
    un = [e for e in cur if e["status"] == "unverified"]
    L += [f"## Unverified ({len(un)}), not in the import set", ""]
    L += [f"- {NAMES[e['category']]}: **{e['name']}** · {e['city']}, {e['country']} · {e['reason']}" for e in un] or ["- (none)"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    os.chdir(wi.ROOT)
    asyncio.run(main())
