import asyncio, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import httpx
from datetime import timedelta
B = "http://localhost:8001/api"


async def main():
    from core.db import db
    from services import data_export
    async with httpx.AsyncClient(base_url=B, timeout=60) as c:
        await c.post("/auth/login", json={"email": "tester@pixelgarage.app", "password": "Garage#Run2026"})
        h = {"X-CSRF-Token": c.cookies.get("csrf_token") or ""}
        uid = (await db.users.find_one({"email": "tester@pixelgarage.app"}, {"user_id": 1}))["user_id"]
        await db.data_exports.delete_many({"user_id": uid}); await db.users.update_one({"user_id": uid}, {"$unset": {"export_slot": ""}})
        r1, r2 = await asyncio.gather(c.post("/account/export", headers=h), c.post("/account/export", headers=h))
        print("1) two at once:", sorted([r1.status_code, r2.status_code]), "| jobs:", await db.data_exports.count_documents({"user_id": uid}))
        for _ in range(20):
            s = (await c.get("/account/export")).json()
            if s["status"] != "running": break
            await asyncio.sleep(1)
        await data_export.run_io(data_export.storage.delete_values_sync, [data_export._key(uid, s["id"])])
        r = await c.get(f"/account/export/{s['id']}/download")
        print("3) download after file gone:", r.status_code, "| status now:", (await c.get("/account/export")).json()["status"])
        await data_export._fail(s["id"], uid)
        r = await c.post("/account/export", headers=h); print("   failed job frees slot:", r.status_code)
        jid = r.json()["id"]
        await asyncio.sleep(3)
        await db.data_exports.update_one({"id": jid}, {"$set": {"status": "running", "heartbeat_at": data_export._now() - timedelta(minutes=11)}})
        print("2) stalled build ->", (await c.get("/account/export")).json()["status"], "| slot freed:", (await db.users.find_one({"user_id": uid}, {"export_slot": 1})).get("export_slot") is None)
        for j in await db.data_exports.find({"user_id": uid}).to_list(10):
            await data_export._expire(j)
        await db.data_exports.delete_many({"user_id": uid}); await db.users.update_one({"user_id": uid}, {"$unset": {"export_slot": ""}})
        print("cleanup done")

asyncio.run(main())
