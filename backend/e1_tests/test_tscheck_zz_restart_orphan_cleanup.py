import subprocess
import time

import httpx
from conftest import ADMIN, API, MEMBER, make_comment, make_vehicle, mdb, now, uuid  # noqa: F401


def test_restart_purges_orphans_idempotent():
    ghost = "tscheck-orphan-ghost-" + uuid.uuid4().hex[:6] if False else None
    import uuid as u
    ghost = f"tscheck-orphan-ghost-{u.uuid4().hex[:6]}"
    cid = make_comment("orphan", "vehicle", ghost, ADMIN)
    live = make_vehicle("orphanlive", ADMIN); lcid = make_comment("orphanlive", "vehicle", live, ADMIN)
    for _ in range(2):
        subprocess.run(["supervisorctl", "restart", "backend"], check=True, capture_output=True)
        for _ in range(60):
            try:
                if httpx.get(f"{API}/openapi.json", timeout=2).status_code == 200: break
            except Exception: pass
            time.sleep(1)
        time.sleep(3)
        assert mdb.comments.count_documents({"id": cid}) == 0
        assert mdb.comment_hearts.count_documents({"comment_id": cid}) == 0
        assert mdb.comments.count_documents({"id": lcid}) == 1
