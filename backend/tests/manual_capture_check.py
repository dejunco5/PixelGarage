import asyncio, base64, json, io, os, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import httpx
from PIL import Image

B = "http://localhost:8001/api"


async def main():
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), (40, 90, 200)).save(buf, "JPEG")
    img = base64.b64encode(buf.getvalue()).decode()
    async with httpx.AsyncClient(base_url=B, timeout=60) as c:
        r = await c.post("/auth/login", json={"email": "tester@example.com", "password": "Garage#Run2026"})
        print("login", r.status_code)
        csrf = c.cookies.get("csrf_token")
        h = {"X-CSRF-Token": csrf} if csrf else {}
        r = await c.post("/capture/manual/upload", headers=h, files={"image": ("p.jpg", base64.b64decode(img), "image/jpeg")},
                         data={"payload": json.dumps({"vehicle_type": "Car", "make": "Mazda",
                                                            "model": "MX-5", "year": "1991", "blur_boxes": [[600, 300, 700, 600]]})})
        print("manual", r.status_code, str(r.json())[:160] if r.status_code != 200 else {k: r.json()["record"].get(k) for k in ("make", "model", "scanned", "sprite_status", "collected")})
        if r.status_code != 200:
            return
        rid = r.json()["record"]["id"]
        r = await c.post(f"/garage/{rid}/collect", headers=h, json={"owned": False})
        print("collect", r.status_code)
        r = await c.get(f"/garage/{rid}")
        print("get", r.status_code, r.json().get("scanned"), str(r.json().get("original_image"))[:40])
        r = await c.post(f"/garage/{rid}/scan-photo", headers=h)
        print("scan-photo no key", r.status_code, r.json().get("detail"))
        r = await c.delete(f"/garage/{rid}", headers=h)
        print("cleanup", r.status_code)

asyncio.run(main())
