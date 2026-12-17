import asyncio, base64, json, io, sys, zipfile, time
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import httpx
from PIL import Image
B = "http://localhost:8001/api"


async def main():
    buf = io.BytesIO(); Image.new("RGB", (300, 200), (20, 160, 60)).save(buf, "JPEG")
    img = base64.b64encode(buf.getvalue()).decode()
    async with httpx.AsyncClient(base_url=B, timeout=60) as c:
        await c.post("/auth/login", json={"email": "tester@example.com", "password": "Garage#Run2026"})
        h = {"X-CSRF-Token": c.cookies.get("csrf_token") or ""}
        from core.db import db
        u = await db.users.find_one({"email": "tester@example.com"}, {"user_id": 1})
        await db.data_exports.delete_many({"user_id": u["user_id"]})
        r = await c.post("/capture/manual/upload", headers=h, files={"image": ("p.jpg", base64.b64decode(img), "image/jpeg")},
                         data={"payload": json.dumps({"vehicle_type": "Car", "make": "Volvo", "model": "240"})})
        rid = r.json()["record"]["id"]; await c.post(f"/garage/{rid}/collect", headers=h, json={"owned": False})
        r = await c.post("/account/export", headers=h); print("start:", r.status_code, r.json().get("status"))
        t0 = time.time(); ping = (await c.get("/auth/email-status")).status_code
        print("app responsive during export:", ping, f"{time.time()-t0:.2f}s")
        for _ in range(30):
            s = (await c.get("/account/export")).json()
            if s["status"] != "running": break
            await asyncio.sleep(1)
        print("status:", s["status"], s.get("size"), "| next:", bool(s.get("next_available_at")))
        r = await c.get(f"/account/export/{s['id']}/download")
        z = zipfile.ZipFile(io.BytesIO(r.content))
        print("download:", r.status_code, r.headers.get("content-disposition"), sorted(z.namelist())[:3])
        r = await c.post("/account/export", headers=h); print("second same day:", r.status_code, r.json()["detail"]["code"])
        await db.data_exports.update_many({"user_id": u["user_id"]}, {"$set": {"status": "failed"}})
        r = await c.post("/account/export", headers=h); print("after a failed one:", r.status_code)
        await asyncio.sleep(4)
        jobs = await db.data_exports.find({"user_id": u["user_id"]}).to_list(10)
        from services import data_export
        for j in jobs:
            await data_export._expire(j)
        await db.data_exports.delete_many({"user_id": u["user_id"]})
        await c.delete(f"/garage/{rid}", headers=h)
        print("cleanup done")

asyncio.run(main())
