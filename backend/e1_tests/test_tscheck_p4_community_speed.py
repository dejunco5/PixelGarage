import time, httpx
from conftest import API
def test_stats_and_leaderboards_fast(member):
    for p in ("/community/stats", "/community/leaderboards"):
        member.get(p, timeout=30)  # warm-up
        times = []
        for _ in range(5):
            t = time.perf_counter(); r = member.get(p, timeout=30); times.append(time.perf_counter() - t)
            assert r.status_code == 200, r.text[:200]
        print(p, [round(x, 3) for x in times])
        assert max(times) <= 1.5, (p, times)
