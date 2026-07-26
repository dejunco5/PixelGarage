import asyncio, os, uuid
from datetime import datetime, timezone
from dotenv import load_dotenv
load_dotenv()
from motor.motor_asyncio import AsyncIOMotorClient
import auth as auth_mod

EMAIL = "qa_admin_split@example.com"
PASSWORD = "AdminSplit9!"

async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    await db.users.delete_many({"email": EMAIL})
    pw = await auth_mod.hash_password(PASSWORD)
    uid = f"user_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    await db.users.insert_one({
        "user_id": uid,
        "email": EMAIL,
        "name": "QA Admin Split",
        "picture": None,
        "password_hash": pw,
        "auth_provider": "email",
        "email_verified": True,
        "is_admin": True,
        "earned_badges": [],
        "onboarded": True,
        "terms_accepted_at": now,
        "terms_version": "2026-07-25",
        "created_at": now,
    })
    print("created", EMAIL, uid)

asyncio.run(main())
