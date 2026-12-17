"""Phase 19 parity: snapshot member-visible API results (guest + admin) and diff before/after (REQ-231, Q-58).
  python3 scripts/p19/api_parity.py before|after|diff
New stored fields (heart_count, make_lc, start) are ignored: they are additive, not member-visible changes."""
import json, sys, requests

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
OUT = "/app/test_reports/phase19"
IGNORE = {"heart_count", "make_lc", "mm_key", "start", "place_pending", "sw", "name_words", "series_end"}
SF = "lat=37.77&lng=-122.42"
FEED = ["sort=newest", "sort=oldest", "sort=make", "sort=hearted", "sort=spotted_newest", f"sort=nearest&{SF}",
        "q=porsche", "type=Car", "color=Red", "rarity=rare", "kind=real", "body=Coupe", "style=pixel", "trait=classic",
        "sort=hearted&type=Car", "sort=hearted&skip=5&limit=5", "limit=50&skip=10"]
COUNTS = ["type", "trait", "livery", "color", "trim", "style", "rarity", "kind", "body"]
PATHS = ([f"/feed?{q}" for q in FEED] + [f"/feed/{c}-counts" for c in COUNTS] + [f"/feed/{c}-counts?type=Car" for c in COUNTS]
         + ["/routes/feed?sort=newest", "/routes/feed?sort=hearted", f"/routes/feed?sort=nearest&{SF}", f"/routes/feed?sort=nearest&lat=40.7&lng=-74&limit=5&skip=2",
            "/encyclopedia", "/encyclopedia?make=Porsche", "/encyclopedia?make=porsche", "/encyclopedia/type-counts", "/encyclopedia/make-counts",
            "/encyclopedia/body-counts", "/community/top-hearts?limit=6", "/community/top-hearts?limit=12&events=true", "/community/stats",
            "/community/leaderboards", "/events", "/events/top",
            "/map/view?w=-180&s=-85&e=180&n=85&zoom=18", "/map/view?w=-180&s=-85&e=180&n=85&zoom=3"])
ADMIN = (["/garage?sort=hearted", "/garage?sort=newest", "/garage?make=Volvo", "/garage?q=volvo", "/routes?sort=hearted", "/routes?sort=newest"]
         + [f"/garage/{c}-counts" for c in COUNTS + ["visibility"]])


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in IGNORE}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def snap(label):
    import re
    out = {}
    g = requests.Session()
    a = requests.Session()
    cred = re.search(r"body:JSON\.stringify\((\{[^)]*\})\)", open("/app/scripts/info_review/p16_sweep.py").read()).group(1)
    a.post(f"{BASE}/auth/login", json=json.loads(re.sub(r"(\w+):", r'"\1":', cred).replace("'", '"')), timeout=20)
    for who, s, paths in (("guest", g, PATHS), ("admin", a, PATHS + ADMIN)):
        for p in paths:
            r = s.get(BASE + p, timeout=60)
            out[f"{who} {p}"] = [r.status_code, strip(r.json()) if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]]
    json.dump(out, open(f"{OUT}/api_{label}.json", "w"), indent=0, sort_keys=True)
    print(label, len(out), "responses")


def diff():
    b, a = json.load(open(f"{OUT}/api_before.json")), json.load(open(f"{OUT}/api_after.json"))
    common = [k for k in b if k in a]
    bad = [k for k in common if b[k] != a[k]]
    for k in bad:
        print("DIFF", k)
    gone, new = sorted(set(b) - set(a)), sorted(set(a) - set(b))
    if gone or new:  # endpoints removed or added since the "before" snapshot (e.g. legacy map endpoints, Phase 21)
        print("only before:", gone, "| only after:", new)
    print("api parity:", len(common), "responses,", len(bad), "difference(s)")


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    diff() if sys.argv[1] == "diff" else snap(sys.argv[1])
