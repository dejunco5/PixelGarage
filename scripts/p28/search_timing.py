"""Phase 28 Q-267: warm p95 of a landmark name search with filters (20 runs each), for the three places.
Usage: python3 scripts/p28/search_timing.py [base_url]  (default http://localhost:8001). Read-only GET requests."""
import statistics
import sys
import time

import requests

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001").rstrip("/")
QUERIES = {
    "encyclopedia": ("/api/landmarks", {"q": "silver", "category": "race_tracks", "country": "United Kingdom", "sort": "name"}),
    "encyclopedia_nearest": ("/api/landmarks", {"q": "air", "category": "airports", "sort": "nearest", "lat": 51.5, "lng": -0.1}),
    "community": ("/api/landmarks/checkins", {"q": "silver", "category": "race_tracks", "country": "United Kingdom", "sort": "loved"}),
}


def p95(xs):
    return sorted(xs)[max(0, int(round(0.95 * len(xs))) - 1)]


def main():
    s = requests.Session()
    out = {}
    for name, (path, params) in QUERIES.items():
        s.get(BASE + path, params=params, timeout=30)  # warm
        times = []
        for _ in range(20):
            t = time.perf_counter()
            r = s.get(BASE + path, params=params, timeout=30)
            times.append((time.perf_counter() - t) * 1000)
            r.raise_for_status()
        out[name] = (round(p95(times), 1), round(statistics.median(times), 1), len(r.json()["items"]))
    for name, (p, med, n) in out.items():
        print(f"{name:22s} p95 {p:7.1f} ms  median {med:6.1f} ms  results {n}")
    worst = max(p for p, _, _ in out.values())
    print(f"worst p95 {worst} ms (Must 500, Plan 150): {'PASS' if worst <= 500 else 'FAIL'}")


if __name__ == "__main__":
    main()
