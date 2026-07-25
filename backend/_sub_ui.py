import asyncio, os, secrets
from datetime import datetime, timezone
from dotenv import load_dotenv
load_dotenv()
from motor.motor_asyncio import AsyncIOMotorClient
import auth as auth_mod

async def main():
    db = AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
    uid = "sub_ui_user"; raw = "SUBTOK_" + secrets.token_urlsafe(20)
    now = datetime.now(timezone.utc)
    await db.users.delete_many({"user_id": uid})
    await db.users.insert_one({"user_id": uid, "email": "sub_ui@example.com", "name": "SubUI",
        "email_verified": True, "auth_provider": "email", "created_at": now.isoformat()})
    await auth_mod.create_session(db, uid, raw)
    print("RAWTOKEN=" + raw)

asyncio.run(main())
