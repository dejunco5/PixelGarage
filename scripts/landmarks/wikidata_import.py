#!/usr/bin/env python3
"""Phase 24 Landmarks data test: pull worldwide landmark candidates for the 11 categories from Wikidata
(CC0), sample Commons photo credits, and write a local staging file + stats + an owner summary.

Writes only local files (never Mongo, never anything members can see):
  backend/data/landmarks/candidates.jsonl, backend/data/landmarks/stats.json,
  test_reports/phase24/landmarks_summary.md

Usage: python3 scripts/landmarks/wikidata_import.py [--contact URL-or-email] [--photo-sample 30]
"""
import argparse
import json
import math
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "backend" / "data" / "landmarks"
REPORT = ROOT / "test_reports" / "phase24" / "landmarks_summary.md"
SPARQL = "https://query.wikidata.org/sparql"
COMMONS = "https://commons.wikimedia.org/w/api.php"
CUTOFFS = (1, 3, 5)  # "any sitelink", 3+, 5+
LANGS = "en,mul,fr,de,es,it,pt,nl,pl,sv,ru,ja,zh,ko,ar,cs,da,fi,no,hu,tr"

# `exclude` drops items that are also an instance of these classes (e.g. port *towns*, railway test tracks);
# `prefer_heritage` builds the starting set from heritage-listed items plus 3+ sitelinks.
# Category -> Wikidata classes. `sub` follows subclasses (P31/P279*); `bands` splits big classes by
# sitelink count so no single query nears the 60 s limit; `heritage` keeps only heritage-designated items.
CATEGORIES = [
    {"key": "race_tracks", "name": "Race Tracks", "classes": [
        ("Q2338524", "motorsport racing track"), ("Q1232319", "kart circuit"), ("Q357121", "dragstrip"),
        ("Q926439", "street circuit"), ("Q29696040", "oval track"), ("Q94196270", "rallycross circuit")]},
    {"key": "roads_passes", "name": "Famous Roads & Passes", "classes": [
        ("Q133056", "mountain pass"), ("Q1406331", "scenic route"), ("Q445741", "historic road"),
        ("Q800517", "National Scenic Byway")], "bands": True, "exclude": ["Q486972"]},
    {"key": "car_culture", "name": "Car-Culture Spots", "classes": [
        ("Q786922", "drive-in theater"), ("Q1259350", "drive-in restaurant"), ("Q1501871", "test track"),
        ("Q55990425", "road test track")], "exclude": ["Q2406527"]},
    {"key": "garages", "name": "Historic Garages & Workshops", "classes": [
        ("Q41793764", "car factory"), ("Q1310967", "automobile repair shop"), ("Q205495", "filling station"),
        ("Q786803", "car dealership"), ("Q1734300", "coachbuilder")], "prefer_heritage": True},
    {"key": "transport_museums", "name": "Transport Museums", "classes": [
        ("Q2516357", "transport museum"), ("Q787934", "automobile museum"), ("Q18704634", "railway museum"),
        ("Q4828724", "aviation museum"), ("Q1863818", "maritime museum"), ("Q1614140", "tramway museum")]},
    {"key": "airports", "name": "Airports & Airfields", "classes": [("Q1248784", "airport")], "bands": True},
    {"key": "marinas_harbours", "name": "Marinas & Harbours", "classes": [
        ("Q721207", "marina"), ("Q283202", "harbour"), ("Q44782", "port")], "bands": True,
     "exclude": ["Q486972"]},
    {"key": "heritage_rail", "name": "Heritage Railways & Stations", "classes": [
        ("Q420962", "heritage railway"), ("Q378445", "rack railway"),
        ("Q55488", "railway station (heritage-designated only)")], "heritage_for": {"Q55488"}},
    {"key": "space", "name": "Space Centres & Launch Sites", "classes": [
        ("Q194188", "spaceport"), ("Q1933026", "launch site"), ("Q1192221", "space center"),
        ("Q1353183", "launch pad")]},
    {"key": "cycling", "name": "Velodromes & Cycling Landmarks", "classes": [
        ("Q830528", "velodrome"), ("Q133305501", "bicycle museum"), ("Q2116321", "rail trail"),
        ("Q109321319", "BMX race track")]},
    {"key": "offroad", "name": "Off-Road & Trail Parks", "classes": [
        ("Q105360482", "motocross circuit"), ("Q113715571", "motocross track"),
        ("Q27896063", "mountain bike trail")]},
]
SITELINK_BANDS = [(1, 2), (2, 3), (3, 5), (5, 10), (10, 100000)]
# Words in a label that suggest the item isn't what its class says (reported as possible misclassifications).
SUSPECT = {
    "cycling": r"\b(stade|stadium|football|fútbol|arena)\b",
    "race_tracks": r"\b(horse|hippodrome|greyhound|racecourse|trotting|harness|stadium)\b",
    "airports": r"\b(heliport|air base|airbase|naval air|military|abandoned|former)\b",
    "marinas_harbours": r"\b(bay|lake|river|town|village|island)\b",
    "space": r"\b(museum|planetarium|observatory)\b",
    "transport_museums": r"\b(art gallery|military|armed forces|army|war)\b",
}


class Fetcher:
    """Polite HTTP: identifying User-Agent, a gap between calls, retry with exponential back-off."""

    def __init__(self, contact, gap=1.0, retries=4, backoff=2.0, session=None, sleep=time.sleep):
        self.headers = {"User-Agent": f"ArtGarageLandmarksTest/0.1 ({contact}) python-requests",
                        "Accept": "application/sparql-results+json, application/json"}
        self.gap, self.retries, self.backoff = gap, retries, backoff
        self.session = session or requests.Session()
        self.sleep = sleep
        self._last = 0.0

    def get_json(self, url, params, timeout=75, retries=None):
        last_err = None
        retries = self.retries if retries is None else retries
        for attempt in range(retries + 1):
            wait = self.gap - (time.monotonic() - self._last)
            if wait > 0:
                self.sleep(wait)
            self._last = time.monotonic()
            try:
                r = self.session.get(url, params=params, headers=self.headers, timeout=timeout)
                if r.status_code == 200:
                    return r.json()
                last_err = f"HTTP {r.status_code}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    break  # not retryable (bad query, forbidden)
                retry_after = r.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else self.backoff ** (attempt + 1)
            except (requests.RequestException, ValueError) as e:
                last_err = type(e).__name__
                delay = self.backoff ** (attempt + 1)
            if attempt < retries:
                self.sleep(delay)
        raise FetchError(last_err)


class FetchError(Exception):
    pass


# ---------- parsing ----------

def parse_point(wkt):
    m = re.match(r"Point\(([-0-9.eE]+) ([-0-9.eE]+)\)", wkt or "")
    if not m:
        return None
    lng, lat = float(m.group(1)), float(m.group(2))
    return (lat, lng) if -90 <= lat <= 90 and -180 <= lng <= 180 else None


def _v(row, key):
    return (row.get(key) or {}).get("value")


def parse_rows(bindings, category_key, class_label):
    """SPARQL bindings -> one candidate per qid (first coordinate / country / image wins)."""
    out = {}
    for row in bindings:
        qid = _v(row, "item").rsplit("/", 1)[-1]
        pt = parse_point(_v(row, "coord"))
        if not pt:
            continue
        if qid in out:
            continue
        label = _v(row, "itemLabel") or qid
        img = _v(row, "img")
        out[qid] = {
            "qid": qid,
            "label": label,
            "label_missing": label == qid,
            "category": category_key,
            "class": class_label,
            "lat": round(pt[0], 6), "lng": round(pt[1], 6),
            "country_qid": (_v(row, "country") or "").rsplit("/", 1)[-1] or None,
            "country": _v(row, "countryLabel"),
            "sitelinks": int(_v(row, "sl") or 0),
            "enwiki": _v(row, "enwiki"),
            "image": requests.utils.unquote(img.rsplit("/", 1)[-1]).replace("_", " ") if img else None,
            "heritage": _v(row, "her") == "true",
        }
    return list(out.values())


def _exclude(exclude):
    return " ".join(f"MINUS {{ ?item wdt:P31 ?x{i} . ?x{i} wdt:P279* wd:{q} . }}" for i, q in enumerate(exclude or []))


def class_query(qid, heritage=False, band=None, lng=None, exclude=None):
    sl = f"FILTER(?sl >= {band[0]} && ?sl < {band[1]})" if band else "FILTER(?sl >= 1)"
    her = "?item wdt:P1435 [] ." if heritage else ""
    if lng:  # longitude slice, for bands too big for one query
        her += f" FILTER(geof:longitude(?coord) >= {lng[0]} && geof:longitude(?coord) < {lng[1]})"
    return f"""SELECT ?item ?itemLabel ?coord ?country ?countryLabel ?sl ?img ?enwiki ?her WHERE {{
  ?item wdt:P31/wdt:P279* wd:{qid} .
  ?item wdt:P625 ?coord .
  {her} {_exclude(exclude)}
  BIND(EXISTS {{ ?item wdt:P1435 [] }} AS ?her)
  ?item wikibase:sitelinks ?sl . {sl}
  OPTIONAL {{ ?item wdt:P17 ?country }}
  OPTIONAL {{ ?item wdt:P18 ?img }}
  OPTIONAL {{ ?enwiki schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "{LANGS}". }}
}}"""


def count_query(qid, heritage=False, exclude=None):
    her = "?item wdt:P1435 [] ." if heritage else ""
    return f"""SELECT (COUNT(DISTINCT ?item) AS ?n) WHERE {{
  ?item wdt:P31/wdt:P279* wd:{qid} . ?item wdt:P625 [] . {her} {_exclude(exclude)} }}"""


def fetch_category(fetcher, cat):
    """All candidates for one category. Any class that still fails after retries marks it incomplete."""
    rows, failed, with_coords = {}, [], 0
    for qid, label in cat["classes"]:
        heritage = qid in cat.get("heritage_for", set())
        try:
            res = fetcher.get_json(SPARQL, {"query": count_query(qid, heritage, cat.get("exclude")), "format": "json"})
            with_coords += int(res["results"]["bindings"][0]["n"]["value"])
            bands = SITELINK_BANDS if cat.get("bands") else [None]
            for band in bands:
                for res in _band_results(fetcher, qid, heritage, band, cat.get("exclude")):
                    for c in parse_rows(res["results"]["bindings"], cat["key"], label):
                        rows.setdefault(c["qid"], c)
        except FetchError as e:
            failed.append(f"{label} ({qid}): {e}")
    return list(rows.values()), failed, with_coords


LNG_SLICES = [(-180 + 45 * i, -180 + 45 * (i + 1) + (1 if i == 7 else 0)) for i in range(8)]


def _band_results(fetcher, qid, heritage, band, exclude=None):
    """One query for the band; if it keeps failing (server timeout), retry it as 8 longitude slices."""
    try:
        return [fetcher.get_json(SPARQL, {"query": class_query(qid, heritage, band, exclude=exclude), "format": "json"},
                                 retries=None if band is None else 1)]
    except FetchError:
        if band is None:
            raise
    return [fetcher.get_json(SPARQL, {"query": class_query(qid, heritage, band, lng, exclude), "format": "json"})
            for lng in LNG_SLICES]


def fetch_continents(fetcher, country_qids):
    """country qid -> continent label (first P30)."""
    out = {}
    qids = sorted(q for q in country_qids if q)
    for i in range(0, len(qids), 150):
        values = " ".join(f"wd:{q}" for q in qids[i:i + 150])
        sparql = f"""SELECT ?c ?contLabel WHERE {{ VALUES ?c {{ {values} }} ?c wdt:P30 ?cont .
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
        try:
            res = fetcher.get_json(SPARQL, {"query": sparql, "format": "json"})
        except FetchError:
            continue
        for row in res["results"]["bindings"]:
            out.setdefault(_v(row, "c").rsplit("/", 1)[-1], _v(row, "contLabel"))
    return out


# ---------- photo credits ----------

USABLE_LICENCE = re.compile(r"^(cc0|public domain|pd|cc[ -]by(-sa)?( [0-9.]+)?|cc-by(-sa)?-[0-9.]+)", re.I)


def credit_usable(meta):
    artist = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value") or "").strip()
    lic = ((meta.get("LicenseShortName") or {}).get("value") or "").strip()
    pd = lic.lower().startswith(("public domain", "pd", "cc0"))
    return bool(lic and USABLE_LICENCE.match(lic) and (artist or pd)), artist, lic


def check_photos(fetcher, filenames):
    """filename -> {usable, artist, licence} via Commons imageinfo/extmetadata (50 titles per call)."""
    out = {}
    for i in range(0, len(filenames), 50):
        chunk = filenames[i:i + 50]
        params = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "extmetadata",
                  "iiextmetadatafilter": "Artist|LicenseShortName", "titles": "|".join(f"File:{f}" for f in chunk)}
        try:
            res = fetcher.get_json(COMMONS, params)
        except FetchError:
            continue
        norm = {n["to"]: n["from"] for n in (res.get("query", {}).get("normalized") or [])}
        for page in (res.get("query", {}).get("pages") or {}).values():
            title = norm.get(page.get("title"), page.get("title", ""))
            name = title.split(":", 1)[-1]
            info = (page.get("imageinfo") or [{}])[0]
            usable, artist, lic = credit_usable(info.get("extmetadata") or {})
            out[name] = {"usable": usable, "artist": artist[:80], "licence": lic}
    return out


# ---------- analysis ----------

def haversine_m(a, b):
    lat1, lng1, lat2, lng2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def cross_category(cands):
    by_qid = defaultdict(set)
    for c in cands:
        by_qid[c["qid"]].add(c["category"])
    return {q: sorted(cs) for q, cs in by_qid.items() if len(cs) > 1}


def near_duplicates(cands, radius_m=200):
    """Pairs of different items within radius_m (grid buckets of ~0.002 deg, neighbours only)."""
    cell = 0.002
    grid = defaultdict(list)
    seen = {}
    for c in cands:
        if c["qid"] in seen:
            continue
        seen[c["qid"]] = c
        grid[(int(c["lat"] // cell), int(c["lng"] // cell))].append(c)
    pairs = []
    for (gy, gx), items in grid.items():
        neigh = [o for dy in (-1, 0, 1) for dx in (-1, 0, 1) for o in grid.get((gy + dy, gx + dx), [])]
        for a in items:
            for b in neigh:
                if a["qid"] < b["qid"] and haversine_m((a["lat"], a["lng"]), (b["lat"], b["lng"])) <= radius_m:
                    pairs.append((a, b))
    return pairs


def recommend_cutoff(counts):
    """Strictest cut-off that still leaves a useful worldwide set."""
    if counts[5] >= 300:
        return 5
    if counts[3] >= 100:
        return 3
    return 1


def pick_samples(cands, cutoff, n=10, per_country=2):
    pool = sorted((c for c in cands if c["sitelinks"] >= cutoff), key=lambda c: (-c["sitelinks"], c["qid"]))
    picked, per = [], Counter()
    for c in pool:
        if per[c.get("country") or "?"] < per_country:
            picked.append(c)
            per[c.get("country") or "?"] += 1
        if len(picked) == n:
            return picked
    for c in pool:  # not enough countries: fill by sitelinks
        if c not in picked:
            picked.append(c)
        if len(picked) == n:
            break
    return picked


def pct(a, b):
    return f"{(100 * a / b):.0f}%" if b else "n/a"


# ---------- run ----------

def run(fetcher, photo_sample=30, seed=24):
    started = time.time()
    all_cands, stats = [], {}
    for cat in CATEGORIES:
        t = time.time()
        cands, failed, with_coords = fetch_category(fetcher, cat)
        all_cands += cands
        counts = {k: sum(1 for c in cands if c["sitelinks"] >= k) for k in CUTOFFS}
        stats[cat["key"]] = {"name": cat["name"], "with_coords": with_coords, "counts": counts,
                             "incomplete": bool(failed), "failed": failed, "seconds": round(time.time() - t, 1)}
        print(f"{cat['name']}: {counts} {'INCOMPLETE ' + '; '.join(failed) if failed else ''}", flush=True)

    continents = fetch_continents(fetcher, {c["country_qid"] for c in all_cands})
    for c in all_cands:
        c["continent"] = continents.get(c["country_qid"])

    rnd = random.Random(seed)
    for cat in CATEGORIES:
        s = stats[cat["key"]]
        cands = [c for c in all_cands if c["category"] == cat["key"]]
        cut = recommend_cutoff(s["counts"])
        if cat.get("prefer_heritage"):
            cut = 3
            at_cut = [c for c in cands if c["sitelinks"] >= 3 or c["heritage"]]
        else:
            at_cut = [c for c in cands if c["sitelinks"] >= cut]
        with_img = [c for c in at_cut if c["image"]]
        sample = rnd.sample(with_img, min(photo_sample, len(with_img)))
        checked = check_photos(fetcher, [c["image"] for c in sample]) if sample else {}
        usable = sum(1 for c in sample if checked.get(c["image"], {}).get("usable"))
        s.update({
            "recommended_cutoff": cut,
            "cutoff_label": "heritage-listed or 3+" if cat.get("prefer_heritage") else f"{cut}+",
            "heritage_downloaded": sum(1 for c in cands if c["heritage"]),
            "starting_size": len(at_cut),
            "with_image": len(with_img),
            "photo_sampled": len(sample), "photo_checked": len(checked), "photo_usable": usable,
            "top_countries": Counter(c["country"] or "(none)" for c in at_cut).most_common(5),
            "continents": dict(Counter(c["continent"] or "(unknown)" for c in at_cut).most_common()),
            "with_enwiki": sum(1 for c in at_cut if c["enwiki"]),
            "classes": dict(Counter(c["class"] for c in at_cut).most_common()),
            "suspect": [c for c in at_cut if re.search(SUSPECT.get(cat["key"], r"$^"), c["label"], re.I)][:8],
            "samples": pick_samples(at_cut, 0),
            "photo_examples": [{"file": f, **v} for f, v in list(checked.items())[:3]],
            "_start": at_cut,
        })
    cross = cross_category(all_cands)
    in_start = {(c["category"], c["qid"]) for s in stats.values() for c in s.pop("_start")}
    recommended = [c for c in all_cands if (c["category"], c["qid"]) in in_start]
    near = near_duplicates(recommended)
    return all_cands, stats, cross, near, round(time.time() - started)


def write_outputs(all_cands, stats, cross, near, elapsed):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "candidates.jsonl", "w") as f:
        for c in sorted(all_cands, key=lambda c: (c["category"], -c["sitelinks"], c["qid"])):
            f.write(json.dumps({k: v for k, v in c.items() if k != "label_missing"}, ensure_ascii=False) + "\n")
    slim = {k: {kk: vv for kk, vv in v.items() if kk not in ("samples", "suspect")} for k, v in stats.items()}
    slim["_totals"] = {"rows": len(all_cands), "distinct_items": len({c["qid"] for c in all_cands}),
                       "cross_category_items": len(cross), "near_duplicate_pairs_200m": len(near),
                       "elapsed_s": elapsed}
    (OUT_DIR / "stats.json").write_text(json.dumps(slim, indent=2, ensure_ascii=False))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(render_summary(all_cands, stats, cross, near, elapsed))


def _link(c):
    return c["enwiki"] or f"https://www.wikidata.org/wiki/{c['qid']}"


def render_summary(all_cands, stats, cross, near, elapsed):
    from summary_text import render  # the prose lives next to this script
    return render(all_cands, stats, cross, near, elapsed, CATEGORIES, CUTOFFS, pct, _link)


def default_contact():
    env = ROOT / "frontend" / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        if line.startswith("REACT_APP_BACKEND_URL="):
            return line.split("=", 1)[1].strip()
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--contact", default=os.environ.get("LANDMARKS_CONTACT") or default_contact(),
                    help="contact URL or email for the User-Agent (Wikidata requires one)")
    ap.add_argument("--photo-sample", type=int, default=30)
    args = ap.parse_args(argv)
    if not args.contact:
        sys.exit("A --contact URL or email is required by the Wikimedia User-Agent policy.")
    fetcher = Fetcher(args.contact)
    write_outputs(*run(fetcher, photo_sample=args.photo_sample))
    print(f"wrote {OUT_DIR / 'candidates.jsonl'}, {OUT_DIR / 'stats.json'} and {REPORT}")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
