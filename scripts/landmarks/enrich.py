"""Phase 25: add place names and Commons photo credits to final_set.jsonl, so the app import is fully offline.
City comes from Wikidata P131 (curated rows keep their curated city); continent from the country; photo credit
from the Commons API (50 titles per request, polite User-Agent). Never Nominatim (PRD §4 SCALABILITY)."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import wikidata_import as wi  # noqa: E402

DATA = wi.ROOT / "backend" / "data" / "landmarks"
THUMB_W = 500


def fetch_cities(f, qids):
    out = {}
    for i in range(0, len(qids), 200):
        values = " ".join(f"wd:{q}" for q in qids[i:i + 200])
        q = f"""SELECT ?i ?pLabel WHERE {{ VALUES ?i {{ {values} }} ?i wdt:P131 ?p .
          SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
        try:
            res = f.get_json(wi.SPARQL, {"query": q, "format": "json"})
        except wi.FetchError:
            continue
        for row in res["results"]["bindings"]:
            label = wi._v(row, "pLabel")
            if label and not re.fullmatch(r"Q\d+", label):
                out.setdefault(wi._v(row, "i").rsplit("/", 1)[-1], label)
    return out


def fetch_photos(f, files):
    """filename -> {file, thumb, page, artist, licence} for files with a usable credit (others are left out)."""
    out = {}
    for i in range(0, len(files), 50):
        chunk = files[i:i + 50]
        params = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata",
                  "iiurlwidth": THUMB_W, "iiextmetadatafilter": "Artist|LicenseShortName",
                  "titles": "|".join(f"File:{x}" for x in chunk)}
        try:
            res = f.get_json(wi.COMMONS, params)
        except wi.FetchError:
            continue
        norm = {n["to"]: n["from"] for n in (res.get("query", {}).get("normalized") or [])}
        for page in (res.get("query", {}).get("pages") or {}).values():
            name = norm.get(page.get("title"), page.get("title", "")).split(":", 1)[-1]
            info = (page.get("imageinfo") or [{}])[0]
            usable, artist, lic = wi.credit_usable(info.get("extmetadata") or {})
            thumb = (info.get("thumburl") or info.get("url") or "").split("?", 1)[0]
            if usable and thumb.startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
                out[name] = {"file": name, "thumb": thumb, "page": info.get("descriptionurl"),
                             "artist": " ".join(artist.split())[:80] or "Public domain", "licence": lic}
    return out


def enrich(f, rows, curated):
    cities = fetch_cities(f, sorted({r["qid"] for r in rows if r.get("qid")}))
    cur_city = {(c["name"], c["category"]): c.get("city") for c in curated}
    by_qid = {(c.get("verification") or {}).get("qid"): c.get("city") for c in curated}
    cont = {}
    for r in rows:
        if r.get("continent") and r.get("country"):
            cont.setdefault(r["country"], r["continent"])
    photos = fetch_photos(f, sorted({r["image"] for r in rows if r.get("image")}))
    for r in rows:
        r["city"] = cur_city.get((r.get("label"), r["category"])) or by_qid.get(r.get("qid")) or cities.get(r.get("qid"))
        r["continent"] = r.get("continent") or cont.get(r.get("country"))
        r["photo"] = photos.get(r.get("image"))
    return rows


def main():
    f = wi.Fetcher(wi.default_contact(), gap=0.5)
    rows = [json.loads(line) for line in open(DATA / "final_set.jsonl")]
    curated = [json.loads(line) for line in open(DATA / "curated.jsonl")]
    enrich(f, rows, curated)
    with open(DATA / "final_set.jsonl", "w") as out:
        for r in rows:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} rows · city {sum(1 for r in rows if r['city'])} · photo {sum(1 for r in rows if r['photo'])} · "
          f"continent {sum(1 for r in rows if r['continent'])}")


if __name__ == "__main__":
    main()
