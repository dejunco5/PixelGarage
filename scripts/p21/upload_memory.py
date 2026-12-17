"""Phase 21 upload memory check (Q-64): 10 concurrent ~9 MB photo uploads; backend worker peak RSS increase <= 150 MB.
Uses a throwaway member (deleted afterwards). Each upload carries a blank make, so it stops right after the image
intake (validation + any resize), without moderation, AI or a saved record.
  python3 scripts/p21/upload_memory.py [json]   (json = the older base64 endpoint, for comparison)"""
import asyncio, base64, io, json, os, random, sys, threading, time, uuid

import subprocess

import requests
from PIL import Image

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
MODE = sys.argv[1] if len(sys.argv) > 1 else "upload"


def big_jpeg(target=8_900_000):
    w, h = int(os.environ.get("P21_W", 3400)), int(os.environ.get("P21_H", 2600))
    q = 95
    while True:
        im = Image.frombytes("RGB", (w, h), random.randbytes(w * h * 3))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=q)
        if out.tell() <= target:
            return out.getvalue()
        q -= 3


def worker_pid():
    """The uvicorn worker serving :8001 (the reloader's child process)."""
    parent = subprocess.run(["pgrep", "-f", "uvicorn.*8001"], capture_output=True, text=True).stdout.split()[0]
    kids = subprocess.run(["pgrep", "-P", parent], capture_output=True, text=True).stdout.split()
    return int(kids[-1] if kids else parent)


def rss(pid):
    for line in open(f"/proc/{pid}/status"):
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) * 1024


async def main():
    from motor.motor_asyncio import AsyncIOMotorClient
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    email, pw = f"p21-upload-{uuid.uuid4().hex[:8]}@example.com", "Upl0ad-check-" + uuid.uuid4().hex[:6]
    s = requests.Session()
    r = s.post(f"{API}/auth/register", json={"email": email, "password": pw, "name": "P21 Upload", "accepted_terms": True})
    await db.users.update_one({"email": email}, {"$set": {"email_verified": True}})
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    csrf = s.cookies.get("csrf_token") or r.headers.get("x-csrf-token")
    img = big_jpeg()
    print("image bytes", len(img), "| mode", MODE)
    pid = worker_pid()
    base = rss(pid)
    peak = [base]
    stop = threading.Event()

    def sample():
        while not stop.is_set():
            peak[0] = max(peak[0], rss(pid))
            time.sleep(0.02)

    def one(_):
        h = {"X-CSRF-Token": csrf} if csrf else {}
        meta = {"vehicle_type": "Car", "make": " ", "model": "x"}
        if MODE == "json":
            return s.post(f"{API}/capture/manual", json={**meta, "image_base64": base64.b64encode(img).decode()}, headers=h).status_code
        return s.post(f"{API}/capture/manual/upload", files={"image": ("p.jpg", img, "image/jpeg")},
                      data={"payload": json.dumps(meta)}, headers=h).status_code

    t = threading.Thread(target=sample)
    t.start()
    t0 = time.time()
    loop = asyncio.get_running_loop()
    codes = await asyncio.gather(*[loop.run_in_executor(None, one, i) for i in range(int(os.environ.get("P21_N", 10)))])
    stop.set()
    t.join()
    inc = (peak[0] - base) / 1e6
    print("status codes", sorted(codes), "| %.1fs" % (time.time() - t0))
    print("worker RSS base %.0f MB, peak %.0f MB, increase %.0f MB -> %s" % (base / 1e6, peak[0] / 1e6, inc, "PASS" if inc <= 150 else "FAIL"))
    uid = (await db.users.find_one({"email": email}, {"user_id": 1}))["user_id"]
    for c in ("users", "user_sessions", "login_attempts", "ai_rate_events", "car_records"):
        await db[c].delete_many({"$or": [{"user_id": uid}, {"email": email}]})
    print("throwaway member removed")


asyncio.run(main())
