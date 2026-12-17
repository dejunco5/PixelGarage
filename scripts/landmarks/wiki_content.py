"""Phase 28 (REQ-350/351/358): add Wikipedia summaries and Wikidata facts to the landmark data files, once, in bulk.
Wikipedia Action API extracts (intro, 3 sentences, 20 titles per request: the API's limit with exsentences) and
Wikidata wbgetentities (50 ids per request), polite User-Agent with retries. Never Nominatim (PRD §4).
Responses are cached so a re-run only fetches what's missing; the files are rewritten idempotently."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).parent))
import wikidata_import as wi  # noqa: E402

DATA = wi.ROOT / "backend" / "data" / "landmarks"
FILES = [DATA / "final_set.jsonl", DATA / "route66_additions.jsonl"]
REPORT_DIR = wi.ROOT / "test_reports" / "phase28"
CACHE = REPORT_DIR / "wiki_cache.json"
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"

PIDS = {"P1619", "P571", "P2043", "P2044", "P1083", "P238", "P239", "P856", "P137", "P1435"}
UNITS_M = {"Q11573": 1.0, "Q828224": 1000.0, "Q253276": 1609.344, "Q3710": 0.3048, "Q174728": 0.01, "Q218593": 0.0254}
# Facts per category, in display order.
FACTS = {
    "race_tracks": ["opened", "length", "capacity", "operator", "website"],
    "roads_passes": ["opened", "length", "altitude", "heritage"],
    "car_culture": ["opened", "heritage", "operator", "website"],
    "garages": ["opened", "heritage", "operator", "website"],
    "transport_museums": ["opened", "heritage", "operator", "website"],
    "airports": ["codes", "opened", "altitude", "operator", "website"],
    "marinas_harbours": ["opened", "operator", "heritage", "website"],
    "heritage_rail": ["opened", "length", "altitude", "operator", "heritage", "website"],
    "space": ["opened", "operator", "altitude", "website"],
    "cycling": ["opened", "length", "capacity", "website"],
    "offroad": ["opened", "length", "altitude", "operator", "website"],
}
LABELS = {"opened": "Opened", "length": "Length", "capacity": "Capacity", "operator": "Operator", "website": "Official website",
          "altitude": "Altitude", "heritage": "Heritage listing", "codes": "Airport codes"}


def title_of(url):
    path = urlparse(url or "").path
    return unquote(path.split("/wiki/", 1)[1]).replace("_", " ") if "/wiki/" in path else None


def clean_summary(text):
    t = " ".join((text or "").split())
    t = re.sub(r"\s*\([^()]*(?:pronunciation|pronounced|listen|\[)[^()]*\)", "", t)  # IPA / pronunciation notes
    t = re.sub(r"\(\s*[;,]?\s*\)", "", t)  # brackets left empty by plain-text extracts
    t = re.sub(r"\s+([,.;])", r"\1", " ".join(t.split())).strip()
    if len(t) > 700:
        t = t[:700].rsplit(". ", 1)[0] + "."
    return t if len(t) >= 40 else ""


def fetch_extracts(f, titles, cache):
    todo = [t for t in titles if t not in cache]
    for i in range(0, len(todo), 20):
        chunk = todo[i:i + 20]
        params = {"action": "query", "format": "json", "formatversion": 2, "prop": "extracts", "exintro": 1,
                  "explaintext": 1, "exsentences": 3, "exlimit": 20, "redirects": 1, "titles": "|".join(chunk)}
        try:
            res = f.get_json(WIKIPEDIA, params)
        except wi.FetchError:
            continue
        q = res.get("query") or {}
        back = {}
        for n in (q.get("normalized") or []) + (q.get("redirects") or []):
            back[n["to"]] = back.get(n["from"], n["from"])
        for page in q.get("pages") or []:
            title = page.get("title", "")
            orig = back.get(title, title)
            while orig in back and back[orig] != orig:
                orig = back[orig]
            cache[orig] = page.get("extract") or ""
        for t in chunk:
            cache.setdefault(t, "")
        if i // 20 % 25 == 0:
            print(f"extracts {i + len(chunk)}/{len(todo)}", flush=True)


def fetch_entities(f, ids, cache, props):
    todo = [q for q in ids if q not in cache]
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        params = {"action": "wbgetentities", "format": "json", "ids": "|".join(chunk), "props": props}
        if props == "labels":
            params["languages"] = "en"
        try:
            res = f.get_json(WIKIDATA, params)
        except wi.FetchError:
            continue
        for qid, ent in (res.get("entities") or {}).items():
            cache[qid] = {k: v for k, v in (ent.get("claims") or {}).items() if k in PIDS} if props == "claims" else ((ent.get("labels") or {}).get("en") or {}).get("value")
        for q in chunk:
            cache.setdefault(q, {} if props == "claims" else None)
        if i // 50 % 20 == 0:
            print(f"{props} {i + len(chunk)}/{len(todo)}", flush=True)


def _values(claims, pid):
    stmts = [s for s in claims.get(pid) or [] if s.get("rank") != "deprecated"]
    stmts.sort(key=lambda s: s.get("rank") != "preferred")
    return [s["mainsnak"]["datavalue"]["value"] for s in stmts if (s.get("mainsnak") or {}).get("datavalue")]


def _num(v, digits=0):
    return f"{v:,.{digits}f}"


def _metres(q):
    unit = (q.get("unit") or "").rsplit("/", 1)[-1]
    if unit not in UNITS_M:
        return None
    return float(q["amount"]) * UNITS_M[unit]


def facts_for(category, claims, labels):
    out = []
    for key in FACTS.get(category, []):
        value, href = None, None
        if key == "opened":
            for pid in ("P1619", "P571"):
                for t in _values(claims, pid):
                    m = re.match(r"\+(\d{3,4})-", t.get("time", "")) if isinstance(t, dict) else None
                    if m and int(t.get("precision", 9)) >= 9:
                        value = str(int(m.group(1)))
                        break
                if value:
                    break
        elif key in ("length", "altitude"):
            for q in _values(claims, "P2043" if key == "length" else "P2044"):
                m = _metres(q) if isinstance(q, dict) else None
                if m is not None and m > 0:
                    km = f"{m / 1000:,.3f}".rstrip("0").rstrip(".") if m < 100000 else _num(m / 1000)
                    value = f"{km} km" if key == "length" else f"{_num(m)} m"
                    break
        elif key == "capacity":
            for q in _values(claims, "P1083"):
                n = float(q["amount"]) if isinstance(q, dict) else 0
                if n >= 1:
                    value = _num(n)
                    break
        elif key == "codes":
            codes = [c for c in (_first(claims, "P238"), _first(claims, "P239")) if c]
            value = " · ".join(codes) or None
        elif key == "website":
            for u in _values(claims, "P856"):
                if isinstance(u, str) and u.startswith(("https://", "http://")):
                    href, value = u, urlparse(u).netloc.removeprefix("www.")
                    break
        else:
            names = [labels.get(v.get("id")) for v in _values(claims, "P137" if key == "operator" else "P1435") if isinstance(v, dict)]
            names = list(dict.fromkeys(n for n in names if n and not re.fullmatch(r"Q\d+", n)))[:2]
            value = " · ".join(names) or None
        if value:
            out.append({"key": key, "label": LABELS[key], "value": value, **({"href": href} if href else {})})
    return out


def _first(claims, pid):
    vals = [v for v in _values(claims, pid) if isinstance(v, str)]
    return vals[0] if vals else None


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {"extracts": {}, "claims": {}, "labels": {}}
    files = {p: [json.loads(x) for x in p.read_text().splitlines() if x.strip()] for p in FILES}
    rows = [r for rs in files.values() for r in rs]
    f = wi.Fetcher(wi.default_contact(), gap=0.4)
    try:
        fetch_extracts(f, sorted({t for r in rows if (t := title_of(r.get("enwiki")))}), cache["extracts"])
        fetch_entities(f, sorted({r["qid"] for r in rows if r.get("qid")}), cache["claims"], "claims")
        refs = {v.get("id") for c in cache["claims"].values() for pid in ("P137", "P1435")
                for v in _values(c, pid) if isinstance(v, dict) and v.get("id")}
        fetch_entities(f, sorted(refs), cache["labels"], "labels")
    finally:
        CACHE.write_text(json.dumps(cache))
    stats = {"rows": len(rows), "with_article": 0, "with_summary": 0, "with_facts": 0, "per_category": {}}
    for r in rows:
        t = title_of(r.get("enwiki"))
        r["summary"] = clean_summary(cache["extracts"].get(t)) if t else ""
        r["facts"] = facts_for(r["category"], cache["claims"].get(r.get("qid")) or {}, cache["labels"]) if r.get("qid") else []
        c = stats["per_category"].setdefault(r["category"], {"rows": 0, "summary": 0, "facts": 0})
        c["rows"] += 1
        c["summary"] += bool(r["summary"])
        c["facts"] += bool(r["facts"])
        stats["with_article"] += bool(t)
        stats["with_summary"] += bool(r["summary"])
        stats["with_facts"] += bool(r["facts"])
    for p, rs in files.items():
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
    pct = lambda n, d: round(100 * n / d, 1) if d else 0.0  # noqa: E731
    stats["summary_pct"], stats["facts_pct"] = pct(stats["with_summary"], len(rows)), pct(stats["with_facts"], len(rows))
    (DATA / "wiki_stats.json").write_text(json.dumps(stats, indent=1))
    lines = ["# Phase 28 Wikipedia/Wikidata coverage (Q-266)", "",
             f"- Landmarks: {len(rows)}; with an English article: {stats['with_article']} ({pct(stats['with_article'], len(rows))}%)",
             f"- With a Wikipedia summary: {stats['with_summary']} (**{stats['summary_pct']}%**, Must 60%, Plan 85%)",
             f"- With at least one Wikidata fact: {stats['with_facts']} ({stats['facts_pct']}%)", "",
             "| Category | Landmarks | Summary % | Facts % |", "|---|---|---|---|"]
    for k, c in sorted(stats["per_category"].items()):
        lines.append(f"| {k} | {c['rows']} | {pct(c['summary'], c['rows'])} | {pct(c['facts'], c['rows'])} |")
    (REPORT_DIR / "wiki_coverage.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: v for k, v in stats.items() if k != "per_category"}))


if __name__ == "__main__":
    main()
