import asyncio, sys, uuid
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import httpx
B = "http://localhost:8001/api"


async def wait(c):
    for _ in range(20):
        s = (await c.get("/account/export")).json()
        if s["status"] != "running":
            return s
        await asyncio.sleep(1)


async def main():
    from core.db import db
    from services import data_export
    async with httpx.AsyncClient(base_url=B, timeout=60) as c:
        await c.post("/auth/login", json={"email": "tester@pixelgarage.app", "password": "Garage#Run2026"})
        h = {"X-CSRF-Token": c.cookies.get("csrf_token") or ""}
        uid = (await db.users.find_one({"email": "tester@pixelgarage.app"}, {"user_id": 1}))["user_id"]
        reset = lambda: asyncio.gather(db.data_exports.delete_many({"user_id": uid}), db.users.update_one({"user_id": uid}, {"$unset": {"export_slot": ""}}))
        await reset()
        rid = str(uuid.uuid4())
        await db.car_records.insert_one({"id": rid, "user_id": uid, "make": "X", "model": "Y", "vehicle_type": "Car", "collected": True,
                                         "original_image": "/api/media/pixelgarage/originals/" + uid + "/missing-photo.jpg"})
        await c.post("/account/export", headers=h)
        s = await wait(c)
        print("missing photo -> export", s["status"], "| can retry now:", (await c.post("/account/export", headers=h)).status_code)
        await db.car_records.delete_one({"id": rid})
        await wait(c)
        s = (await c.get("/account/export")).json()
        await data_export.run_io(data_export.storage.delete_values_sync, [data_export._key(uid, s["id"])])
        print("file gone -> download", (await c.get(f"/account/export/{s['id']}/download")).status_code,
              "| next_available:", (await c.get("/account/export")).json().get("next_available_at"),
              "| new export:", (await c.post("/account/export", headers=h)).status_code)
        await wait(c)
        for j in await db.data_exports.find({"user_id": uid}).to_list(10):
            await data_export._expire(j)
        await reset()

asyncio.run(main())
