"""Setup helper: register + verify two throwaway accounts, print their user_ids + emails."""
import os, sys, secrets, asyncio, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from motor.motor_asyncio import AsyncIOMotorClient
import auth as auth_mod
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL", "https://ios-garage-shell--7voybms7.preview.emergentagent.com").rstrip("/")
PW = "TestPass9!"

async def make(email):
    r = requests.post(f"{BASE}/api/auth/register", json={"email": email, "password": PW, "name": "PrivUI"})
    assert r.status_code == 200, r.text
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    u = await db.users.find_one({"email": email})
    raw = "tok_" + secrets.token_urlsafe(8)
    now = datetime.now(timezone.utc)
    await db.email_verifications.insert_one({
        "user_id": u["user_id"], "email": email,
        "token_hash": auth_mod.hash_token(raw),
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(hours=24)).isoformat(),
        "expires_at_ts": now + timedelta(hours=24),
    })
    v = requests.post(f"{BASE}/api/auth/verify-email", json={"token": raw})
    assert v.status_code == 200, v.text
    return u["user_id"]

async def cleanup(emails):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for em in emails:
        u = await db.users.find_one({"email": em})
        if u:
            await db.user_sessions.delete_many({"user_id": u["user_id"]})
        await db.users.delete_many({"email": em})
        await db.email_verifications.delete_many({"email": em})

async def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "setup"
    if cmd == "setup":
        ea = f"qa_privui_a+{secrets.token_hex(3)}@example.com"
        eb = f"qa_privui_b+{secrets.token_hex(3)}@example.com"
        ua = await make(ea)
        ub = await make(eb)
        print(json.dumps({"email_a": ea, "uid_a": ua, "email_b": eb, "uid_b": ub, "pw": PW}))
    elif cmd == "cleanup":
        await cleanup(sys.argv[2:])
        print("cleanup done")

asyncio.run(main())
