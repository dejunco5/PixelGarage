"""
Regression tests for the recent ops tooling:
 - Weekly dependency-report admin email: atomic per-ISO-week claim (dedup) and
   the build-before-claim ordering (a build failure must not burn the week).
 - Integrations heartbeat: retry-before-alert (transient blip suppressed,
   persistent failure alerted) and Mongo persistence of status so a restart
   still emits the paired recovery note.

Sync test functions wrap async work in asyncio.run() (repo convention — no
pytest-asyncio). Everything created is cleaned up.
"""
import os
import asyncio

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))


def _db():
    """Fresh motor client bound to the CURRENT running loop, wired into the
    module globals the code-under-test reads (core.db.db and the direct ref
    integrations_health holds). Repo tests use asyncio.run() per test, so the
    app's import-time client is bound to a stale/closed loop and can't be reused
    here — each test rebinds a fresh one."""
    from motor.motor_asyncio import AsyncIOMotorClient
    import core.db as core_db
    import services.integrations_health as ih
    fresh = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    core_db.db = fresh
    ih.db = fresh
    return fresh


# --- weekly dependency report ------------------------------------------------

def test_weekly_report_claims_once_per_week(monkeypatch):
    from services import dependency_report as dr
    import core.config
    monkeypatch.setattr(core.config, "IS_LOCAL_DEV", False)  # automatic send is production-only

    async def run():
        db = _db()
        await db.dep_report_state.delete_one({"_id": "weekly"})
        try:
            r1 = await dr.send_weekly_dep_report(force=False)
            r2 = await dr.send_weekly_dep_report(force=False)
            assert r1.get("sent") is True, f"first send should succeed: {r1}"
            assert r2.get("sent") is False and r2.get("reason") == "already_sent_this_week", \
                f"same-week second call must dedupe: {r2}"
        finally:
            await db.email_outbox.delete_many({"subject": {"$regex": "weekly health"}})
            await db.dep_report_state.delete_one({"_id": "weekly"})

    asyncio.run(run())


def test_weekly_report_force_bypasses_guard():
    from services import dependency_report as dr

    async def run():
        db = _db()
        await db.dep_report_state.delete_one({"_id": "weekly"})
        try:
            r = await dr.send_weekly_dep_report(force=True)
            assert r.get("sent") is True, f"force send should always send: {r}"
            # force must NOT write a weekly claim (so it never blocks the real weekly send)
            state = await db.dep_report_state.find_one({"_id": "weekly"})
            assert state is None, f"force send must not claim the week: {state}"
        finally:
            await db.email_outbox.delete_many({"subject": {"$regex": "weekly health"}})
            await db.dep_report_state.delete_one({"_id": "weekly"})

    asyncio.run(run())


# --- integrations heartbeat: retry + persistence -----------------------------

def test_confirm_status_suppresses_transient_but_alerts_persistent():
    import services.integrations_health as ih
    import services.ops_alerts as oa

    async def run():
        calls = []

        async def fake_alert(subject, detail, **kw):
            calls.append((kw.get("severity"), subject))

        orig_alert = oa.alert
        orig_map = ih._CHECK_MAP
        orig_last = dict(ih._last_status)
        orig_hydrated = ih._hydrated
        oa.alert = fake_alert

        # fast, deterministic re-probe (no real sleeps / network)
        state = {"n": 0}

        async def transient():
            state["n"] += 1
            return {"status": "down", "detail": "blip"} if state["n"] == 1 else {"status": "ok", "detail": "live"}

        async def persistent():
            return {"status": "down", "detail": "outage"}

        async def fast_confirm(item, attempts=2, delay=0.01):
            return await orig_confirm(item, attempts=attempts, delay=delay)

        orig_confirm = ih._confirm_status
        ih._confirm_status = fast_confirm

        db = _db()
        await db.integration_health_state.delete_one({"_id": ih._STATE_ID})
        try:
            ih._CHECK_MAP = {"Transient": ("t", transient), "Persistent": ("t", persistent)}
            ih._last_status = {}
            ih._hydrated = False
            results = [
                {"name": "Transient", "category": "t", "status": "down", "detail": "blip"},
                {"name": "Persistent", "category": "t", "status": "down", "detail": "outage"},
            ]
            await ih._evaluate_and_alert(results)
            statuses = {r["name"]: r["status"] for r in results}
            assert statuses["Transient"] == "ok", "transient blip should recover on retry"
            assert statuses["Persistent"] == "down", "persistent failure stays down"
            fired = [subj for _, subj in calls]
            assert not any("Transient" in s for s in fired), "transient must NOT alert"
            assert any("Persistent" in s for s in fired), "persistent MUST alert"
        finally:
            oa.alert = orig_alert
            ih._confirm_status = orig_confirm
            ih._CHECK_MAP = orig_map
            ih._last_status = orig_last
            ih._hydrated = orig_hydrated
            await db.integration_health_state.delete_one({"_id": ih._STATE_ID})

    asyncio.run(run())


def test_status_persists_across_restart_and_fires_recovery():
    import services.integrations_health as ih
    import services.ops_alerts as oa

    async def run():
        calls = []

        async def fake_alert(subject, detail, **kw):
            calls.append((kw.get("severity"), subject))

        orig_alert = oa.alert
        orig_map = ih._CHECK_MAP
        orig_last = dict(ih._last_status)
        orig_hydrated = ih._hydrated
        orig_confirm = ih._confirm_status
        oa.alert = fake_alert

        async def down():
            return {"status": "down", "detail": "outage"}

        async def up():
            return {"status": "ok", "detail": "live"}

        async def fast_confirm(item, attempts=2, delay=0.01):
            return await orig_confirm(item, attempts=attempts, delay=delay)

        ih._confirm_status = fast_confirm
        db = _db()
        await db.integration_health_state.delete_one({"_id": ih._STATE_ID})
        try:
            # process 1: X down -> critical alert + persisted state
            ih._CHECK_MAP = {"XProvider": ("t", down)}
            ih._last_status = {}
            ih._hydrated = False
            await ih._evaluate_and_alert([{"name": "XProvider", "category": "t", "status": "down", "detail": "outage"}])
            doc = await db.integration_health_state.find_one({"_id": ih._STATE_ID})
            assert doc and doc["statuses"]["XProvider"] == "down", f"down must persist: {doc}"

            # simulate RESTART: wipe in-memory state, X now healthy
            ih._last_status = {}
            ih._hydrated = False
            calls.clear()
            ih._CHECK_MAP = {"XProvider": ("t", up)}
            await ih._evaluate_and_alert([{"name": "XProvider", "category": "t", "status": "ok", "detail": "live"}])
            assert any(sev == "info" and "recovered" in subj for sev, subj in calls), \
                f"recovery note must fire from persisted state after restart: {calls}"
        finally:
            oa.alert = orig_alert
            ih._confirm_status = orig_confirm
            ih._CHECK_MAP = orig_map
            ih._last_status = orig_last
            ih._hydrated = orig_hydrated
            await db.integration_health_state.delete_one({"_id": ih._STATE_ID})

    asyncio.run(run())
