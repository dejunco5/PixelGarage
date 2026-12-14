import subprocess, time
from conftest import *
def _restart():
    subprocess.run(["supervisorctl", "restart", "backend"], check=True, capture_output=True)
    for _ in range(60):
        try:
            if httpx.get(f"{API}/openapi.json", timeout=2).status_code == 200: break
        except Exception: pass
        time.sleep(1)
    time.sleep(3)
def test_restart_sweeps_route_event_photo_orphans():
    a = tsuser()
    orphans = [plant(t, f"tscheck-ghost-{uuid.uuid4().hex[:6]}", a.user_id) for t in ("route", "event", "event_photo")]
    eid = mk_event(a.user_id)
    live = [plant("route", mk_route(a.user_id), a.user_id), plant("event", eid, a.user_id), plant("event_photo", mk_photo(eid, a.user_id), a.user_id)]
    _restart(); s1 = state(orphans)
    assert s1["comments"] == 0 and s1["hearts"] == 0, s1
    assert state(live)["comments"] == 3
    _restart(); assert state(live)["comments"] == 3 and state(live)["hearts"] == 3
