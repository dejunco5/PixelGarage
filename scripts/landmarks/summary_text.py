"""Plain-English owner summary for the Phase 24 landmarks data test (rendered from the run's stats)."""
from pathlib import Path

NOTES = Path(__file__).resolve().parent / "reviewer_notes.md"
# How each category's landmarks occupy the ground (drives the check-in range proposal).
SHAPE = {
    "race_tracks": ("large site", "1.5 km from the point, or anywhere inside the circuit's outline once admins draw it"),
    "roads_passes": ("line", "passes: 500 m of the summit point; roads: within 300 m of any admin-placed waypoint along the route"),
    "car_culture": ("point", "250 m"),
    "garages": ("point", "200 m"),
    "transport_museums": ("point", "300 m"),
    "airports": ("large site", "3 km for airports with a scheduled-service runway, 1.5 km for airfields"),
    "marinas_harbours": ("large site", "1 km (ports and harbours span a waterfront)"),
    "heritage_rail": ("line + points", "stations 300 m; whole heritage lines via waypoints at each station, 300 m each"),
    "space": ("large site", "5 km for spaceports (pads sit inside fenced zones), 1 km for visitor centres"),
    "cycling": ("point / line", "velodromes 300 m; rail trails via waypoints, 300 m each"),
    "offroad": ("large site", "1 km"),
}
FILL = {
    "car_culture": "Seed a hand-curated list (famous drive-ins, diners, cruise strips, car-meet spots, tuning landmarks); "
                   "then rely on member suggestions with admin review (Phase 26). Wikidata holds about 4,450 drive-in "
                   "cinemas with coordinates, but only a few dozen have a Wikipedia article and many have closed, so "
                   "they need checking before use.",
    "garages": "The starting set is heritage-listed or 3+ sitelinks (mostly US heritage-listed service stations, plus famous "
               "coachbuilders and factories). Add a hand-curated list of famous workshops (tuners, restorers, race-team "
               "garages) and let member suggestions fill the long tail.",
    "offroad": "Wikidata barely models off-road parks. Hand-curate a starter list per continent (well-known 4x4 parks, MX "
               "tracks, trail centres) and lean on member suggestions.",
    "cycling": "Add the famous Grand Tour climbs (already in Famous Roads & Passes) as cross-listed cycling landmarks, plus a "
               "short hand-curated list (cycling museums, iconic routes).",
    "space": "The set is small but genuinely complete; merge launch pads into their parent spaceport so one site isn't "
             "listed ten times.",
}


# Extra advice for the recommendations table where the plain cut-off isn't enough.
TABLE_NOTE = {
    "airports": "tighten: IATA code + 20+ sitelinks gives ~1,259 (bot articles inflate airport sitelinks)",
    "roads_passes": "admin review: many 5+ passes are footpaths with no road",
    "marinas_harbours": "drop naval bases and port towns on import",
    "heritage_rail": "good; mostly heritage-listed city stations",
    "transport_museums": "good; includes museum ships",
}


def _row(cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def render(all_cands, stats, cross, near, elapsed, categories, cutoffs, pct, link):
    L = []
    a = L.append
    total = len({c["qid"] for c in all_cands})
    incomplete = [s["name"] for s in stats.values() if s["incomplete"]]
    a("# Landmarks data test (Phase 24): what Wikidata gives us")
    a("")
    a(f"Run on the pod against the Wikidata query service and the Commons API in {elapsed // 60} min {elapsed % 60} s. "
      f"{total:,} distinct items with coordinates and at least one Wikipedia article came back across the 11 categories. "
      "Nothing was written to the app database and nothing is visible to members; the staging file is "
      "`backend/data/landmarks/candidates.jsonl` (stats in `stats.json`).")
    a("")
    a("**Sitelinks** = how many Wikipedia language editions have an article about the item. It is the notability "
      "measure used below: 1+ (\"any sitelink\"), 3+ and 5+.")
    a("")
    if incomplete:
        a(f"**Incomplete categories:** {', '.join(incomplete)}. Their queries kept failing after retries; the numbers below "
          "are partial (see the end of this summary).")
    else:
        a("**Every category's queries completed** (no category is marked incomplete).")
    a("")

    a("## 1. Headline numbers")
    a("")
    a(_row(["Category", "With coords (any)", "1+ sitelinks", "3+", "5+", "Recommended cut-off", "Starting size",
            "Photo on item", "Photo credit usable (sample)"]))
    a(_row(["---"] * 9))
    for cat in categories:
        s = stats[cat["key"]]
        c = s["counts"]
        a(_row([s["name"] + (" (incomplete)" if s["incomplete"] else ""), f"{s['with_coords']:,}", f"{c[1]:,}",
                f"{c[3]:,}", f"{c[5]:,}", s["cutoff_label"], f"{s['starting_size']:,}",
                pct(s["with_image"], s["starting_size"]),
                f"{pct(s['photo_usable'], s['photo_sampled'])} of {s['photo_sampled']}"]))
    strong = sum(1 for s in stats.values() if s["starting_size"] >= 50)
    a("")
    a(f"**Coverage target (Q-256):** {strong} of 11 categories have at least 50 worldwide candidates at the "
      "recommended cut-off (Must: 8, Plan: 11).")
    a("")
    a("\"With coords (any)\" counts every Wikidata item of those classes that has coordinates, including ones without "
      "any Wikipedia article; only items with 1+ sitelinks were downloaded to the staging file.")
    a("")

    a("## 2. Where they are")
    a("")
    a(_row(["Category", "Top countries (at the cut-off)", "Continents"]))
    a(_row(["---"] * 3))
    for cat in categories:
        s = stats[cat["key"]]
        top = ", ".join(f"{n} {k}" for k, n in s["top_countries"])
        cont = ", ".join(f"{k} {pct(n, s['starting_size'])}" for k, n in s["continents"].items())
        a(_row([s["name"], top or "-", cont or "-"]))
    a("")

    a("## 3. Photos and credits")
    a("")
    a("\"Photo on item\" is the share of the starting set whose Wikidata item names a Commons image (P18). For about 30 "
      "of those per category, the Commons API was asked for the author and licence; \"usable\" means a licence we can "
      "show with a credit line (CC0, public domain, CC BY or CC BY-SA) and a named author (or public domain).")
    a("")
    a(_row(["Category", "Photo on item", "Sampled", "Usable credit", "Est. usable photo overall", "Example credit"]))
    a(_row(["---"] * 6))
    for cat in categories:
        s = stats[cat["key"]]
        ex = next((e for e in s["photo_examples"] if e["usable"]), None)
        est = (s["with_image"] / s["starting_size"] * s["photo_usable"] / s["photo_sampled"]) if s["starting_size"] and s["photo_sampled"] else 0
        a(_row([s["name"], pct(s["with_image"], s["starting_size"]), s["photo_sampled"],
                pct(s["photo_usable"], s["photo_sampled"]), f"{est * 100:.0f}%",
                f"{ex['artist'][:40]} · {ex['licence']}" if ex else "-"]))
    a("")
    a("Anything without a usable photo falls back to the category placeholder, as agreed.")
    a("")

    a("## 4. Duplicates")
    a("")
    a(f"- **In more than one category:** {len(cross)} items. Examples:")
    by_qid = {c["qid"]: c for c in all_cands}
    names = {cat["key"]: cat["name"] for cat in categories}
    for q, cs in list(cross.items())[:8]:
        a(f"  - {by_qid[q]['label']} ({q}): {' + '.join(names[k] for k in cs)}")
    same_cat = [p for p in near if p[0]["category"] == p[1]["category"]]
    a(f"- **Different items within 200 m of each other** (recommended cut-offs): {len(near)} pairs, {len(same_cat)} of "
      "them in the same category. Typical cases: a museum and its building, a spaceport and its launch pads, a "
      "station and the heritage line it serves. Examples:")
    for x, y in same_cat[:8]:
        a(f"  - {x['label']} ↔ {y['label']} ({names[x['category']]})")
    a("- Phase 25 should keep one landmark per place: same-category pairs within 200 m are merged under the item with "
      "more sitelinks, and cross-category items keep a single landmark that lists both categories.")
    a("")

    a("## 5. Ten samples per category")
    a("")
    a("Picked at the recommended cut-off by most sitelinks, at most two per country so the list isn't all one country. "
      "Links go to English Wikipedia, or to Wikidata when there is no English article.")
    for cat in categories:
        s = stats[cat["key"]]
        a("")
        a(f"### {s['name']} (cut-off {s['cutoff_label']})")
        a("")
        for c in s["samples"]:
            a(f"- [{c['label']}]({link(c)}) · {c.get('country') or 'no country'} · {c['sitelinks']} sitelinks")
        if not s["samples"]:
            a("- (none)")
    a("")

    a("## 6. Recommendations")
    a("")
    a("Rule used: 5+ sitelinks where that still leaves 300+ landmarks, otherwise 3+ where that leaves 100+, otherwise "
      "any sitelink. Higher cut-offs drop bot-generated stubs (see Surprises) and keep the set recognisable.")
    a("")
    a(_row(["Category", "Cut-off", "Starting size", "Notes"]))
    a(_row(["---"] * 4))
    for cat in categories:
        s = stats[cat["key"]]
        weak = s["starting_size"] < 50
        a(_row([s["name"], s["cutoff_label"], f"~{s['starting_size']:,}",
                "weak: fill plan below" if weak or cat["key"] in FILL else TABLE_NOTE.get(cat["key"], "good to import")]))
    a("")
    a("### Weak categories and how to fill them")
    a("")
    for cat in categories:
        s = stats[cat["key"]]
        if s["starting_size"] < 50 or cat["key"] in FILL:
            a(f"- **{s['name']}** ({s['starting_size']} at {s['cutoff_label']}): "
              f"{FILL.get(cat['key'], 'Hand-curate a starter list and use member suggestions.')}")
    a("")
    a("### Check-in range (landmarks that aren't a single point)")
    a("")
    a("Wikidata gives one coordinate per item, even for roads, airports and circuits, and we can't use OpenStreetMap "
      "outlines. Proposal: a check-in counts when the member's GPS fix is within the radius below of the landmark point, "
      "with the GPS accuracy added on (capped at 100 m). Line-shaped landmarks get admin-placed waypoints in Phase 25, "
      "and a check-in at any waypoint counts.")
    a("")
    a(_row(["Category", "Shape", "Proposed range"]))
    a(_row(["---"] * 3))
    for cat in categories:
        shape, rng = SHAPE[cat["key"]]
        a(_row([stats[cat["key"]]["name"], shape, rng]))
    a("")

    a("## 7. Surprises and possible misclassifications")
    a("")
    for cat in categories:
        s = stats[cat["key"]]
        if s["suspect"]:
            a(f"- **{s['name']}**: " + "; ".join(f"{c['label']} ({c['qid']})" for c in s["suspect"][:6]))
    missing = sum(1 for c in all_cands if c.get("label_missing"))
    no_country = sum(1 for c in all_cands if not c.get("country"))
    a(f"- {missing} items have no label in any of the {21} languages tried; {no_country} have no country (mostly at sea "
      "or disputed areas).")
    if NOTES.exists():
        a("")
        a(NOTES.read_text().strip())
    a("")
    if incomplete:
        a("## Incomplete categories")
        a("")
        for s in stats.values():
            if s["incomplete"]:
                a(f"- {s['name']}: " + "; ".join(s["failed"]))
        a("")
    a("## Method")
    a("")
    a("For each category, `scripts/landmarks/wikidata_import.py` queries each class (with its subclasses) for items "
      "with coordinates, splitting the big classes by sitelink band so each query stays well under Wikidata's 60 s limit. "
      "It sends an identifying User-Agent, waits at least 1 s between calls and retries with back-off (honouring "
      "Retry-After); a class that still fails marks its category incomplete instead of stopping the run. Classes used:")
    a("")
    for cat in categories:
        a(f"- {cat['name']}: " + ", ".join(f"{lbl} ({q})" for q, lbl in cat["classes"]))
    return "\n".join(L) + "\n"
