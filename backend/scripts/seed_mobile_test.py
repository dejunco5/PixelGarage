import asyncio, os, sys
sys.path.insert(0, "/app/backend")
from motor.motor_asyncio import AsyncIOMotorClient
import bcrypt
from datetime import datetime, timezone

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

async def main():
    c = AsyncIOMotorClient(MONGO_URL)
    db = c[DB_NAME]
    await db.users.delete_many({"user_id": {"$in": ["mobiletester_001", "mobileadmin_001"]}})
    email = "mobiletester@example.com"
    pw = "Mobile1234!"
    ph = bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt()).decode()
    now = datetime.now(timezone.utc).isoformat()
    await db.users.delete_many({"email": email})
    await db.users.insert_one({
        "user_id": "mobiletester_001",
        "email": email,
        "name": "Mobile Tester",
        "picture": None,
        "password_hash": ph,
        "auth_provider": "email",
        "email_verified": True,
        "is_admin": False,
        "earned_badges": [],
        "created_at": now,
    })
    # Admin account too
    aemail = "mobileadmin@example.com"
    apw = "Admin1234!"
    aph = bcrypt.hashpw(apw.encode()[:72], bcrypt.gensalt()).decode()
    await db.users.delete_many({"email": aemail})
    await db.users.insert_one({
        "user_id": "mobileadmin_001",
        "email": aemail,
        "name": "Mobile Admin",
        "picture": None,
        "password_hash": aph,
        "auth_provider": "email",
        "email_verified": True,
        "is_admin": True,
        "earned_badges": [],
        "created_at": now,
    })
    print("seeded", email, "/", pw, "and", aemail, "/", apw)
    c.close()

asyncio.run(main())
