"""Phase 27: verify the Route 66 stops missing from the set with the 24c rules (Wikidata/Wikipedia name match:
2 km strict, then the Wikidata re-check; never Nominatim) and write `route66_additions.jsonl` in final_set format.
The app imports that file through an idempotent migration."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import enrich  # noqa: E402
import finalize as fz  # noqa: E402
import wikidata_import as wi  # noqa: E402

OUT = wi.ROOT / "backend" / "data" / "landmarks" / "route66_additions.jsonl"
# name | city | category | claimed lat | lng | about
STOPS = """Blue Whale of Catoosa|Catoosa|car_culture|36.1951|-95.7225|The smiling Route 66 whale at a Catoosa swimming hole, built in the early 1970s
Gemini Giant|Wilmington|car_culture|41.3077|-88.1467|The towering Muffler Man astronaut outside the old Launching Pad drive-in on Route 66
Hackberry General Store|Hackberry|garages|35.3693|-113.7247|An old Route 66 service station and store full of roadside memorabilia
Santa Monica Pier|Santa Monica|car_culture|34.0094|-118.4973|The Pacific end of Route 66, with its "End of the Trail" sign
Meramec Caverns|Stanton|car_culture|38.2034|-91.0956|Show caves made famous by barn-roof adverts all along Route 66
Munger Moss Motel|Lebanon|car_culture|37.6806|-92.6555|A classic neon-signed Route 66 motel, open since 1946
Arcadia Round Barn|Arcadia|car_culture|35.6620|-97.3260|The 1898 round barn beside Route 66 in Arcadia, Oklahoma
Ed Galloway's Totem Pole Park|Foyil|car_culture|36.4170|-95.5196|Ed Galloway's folk-art totem poles just off Route 66
Jackson Conoco Service Station|El Reno|garages|35.5314|-97.9542|A listed 1930s Conoco station on Route 66 in El Reno
Rock Cafe|Stroud|car_culture|35.7486|-96.6566|A 1939 Route 66 cafe built from local sandstone
Ariston Cafe|Litchfield|car_culture|39.1764|-89.6522|One of the oldest family-run cafes on Route 66, open since 1924
El Rancho Hotel|Gallup|car_culture|35.5281|-108.7359|The Route 66 hotel where Hollywood stars stayed while filming westerns"""


def main():
    f = wi.Fetcher(wi.default_contact(), gap=0.5)
    rows, failed = [], []
    for line in STOPS.splitlines():
        name, city, cat, lat, lng, about = line.split("|")
        e = {"name": name, "city": city, "country": "United States", "category": cat, "claimed": (float(lat), float(lng))}
        v = None
        for match in (fz.wikidata_match, fz.wikipedia_match, fz.wikidata_recheck):
            try:
                v = match(f, e)
            except wi.FetchError:
                v = None
            if v:
                break
        if not v or not v.get("qid"):
            failed.append(name)
            continue
        ent = f.get_json(fz.WD_API, {"action": "wbgetentities", "ids": v["qid"], "props": "claims", "format": "json"})
        p18 = ((ent.get("entities", {}).get(v["qid"], {}).get("claims") or {}).get("P18") or [{}])[0]
        image = ((p18.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        photo = enrich.fetch_photos(f, [image]).get(image) if image else None
        rows.append({"qid": v["qid"], "label": name, "category": cat, "categories": [cat], "class": "curated",
                     "lat": v["lat"], "lng": v["lng"], "country": "United States", "continent": "North America",
                     "city": city, "reason": about, "enwiki": v.get("enwiki"), "image": image, "photo": photo,
                     "checkin": fz.checkin_for(cat, "curated"), "waypoints": [], "source": f"route66 ({v['source']})"})
        print("verified", name, v["qid"], v["source"], v.get("distance_m"))
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"{len(rows)} verified, not verified: {failed}")


if __name__ == "__main__":
    main()
