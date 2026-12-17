import asyncio, base64, json, io, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import httpx
from PIL import Image
B = "http://localhost:8001/api"


async def main():
    from core.db import db
    from services import data_export
    buf = io.BytesIO(); Image.new("RGB", (300, 200), (90, 60, 30)).save(buf, "JPEG")
    img = base64.b64encode(buf.getvalue()).decode()
    async with httpx.AsyncClient(base_url=B, timeout=60) as c:
        await c.post("/auth/login", json={"email": "tester@example.com", "password": "Garage#Run2026"})
        h = {"X-CSRF-Token": c.cookies.get("csrf_token") or ""}
        uid = (await db.users.find_one({"email": "tester@example.com"}, {"user_id": 1}))["user_id"]
        r = await c.post("/capture/manual/upload", headers=h, files={"image": ("p.jpg", base64.b64decode(img), "image/jpeg")},
                         data={"payload": json.dumps({"vehicle_type": "Car", "make": "Saab", "model": "900"})})
        rid = r.json()["record"]["id"]; await c.post(f"/garage/{rid}/collect", headers=h, json={"owned": False})
        photo = (await c.get(f"/garage/{rid}")).json()["original_image"]
        async with httpx.AsyncClient(timeout=30) as anon:
            print("photo (public):", (await anon.get("http://localhost:8001" + photo)).status_code)
            await db.data_exports.delete_many({"user_id": uid}); await db.users.update_one({"user_id": uid}, {"$unset": {"export_slot": ""}})
            jid = (await c.post("/account/export", headers=h)).json()["id"]
            for _ in range(20):
                if (await c.get("/account/export")).json()["status"] != "running": break
                await asyncio.sleep(1)
            print("export via public media route:", (await anon.get(f"{B}/media/{data_export._key(uid, jid)}")).status_code)
            print("export via signed-in download:", (await c.get(f"/account/export/{jid}/download")).status_code)
            body = {"make": "Saab", "model": "900", "vehicle_type": "Car"}
            print("vehicle-info, signed in, no token:", (await c.post("/vehicle-info", json=body)).status_code)
            r = await c.post("/vehicle-info", headers=h, json=body)
            print("vehicle-info, signed in, with token:", r.status_code, "(not csrf)" if "csrf" not in r.text else r.text[:80])
            r = await anon.post(f"{B}/vehicle-info", json=body)
            print("vehicle-info, signed out:", r.status_code, "(not csrf)" if "csrf" not in r.text else "CSRF BLOCKED")
        for j in await db.data_exports.find({"user_id": uid}).to_list(10):
            await data_export._expire(j)
        await db.data_exports.delete_many({"user_id": uid}); await db.users.update_one({"user_id": uid}, {"$unset": {"export_slot": ""}})
        await c.delete(f"/garage/{rid}", headers=h)

asyncio.run(main())
