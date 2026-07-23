"""Registers a throwaway user via /api/auth/register, elevates to is_pro=true in Mongo,
prints the credentials so playwright can log in, then (called again) cleans up.
"""
import os, sys, uuid, requests, asyncio
from motor.motor_asyncio import AsyncIOMotorClient

BASE = os.environ.get("REACT_APP_BACKEND_URL", "https://garage-demo.preview.emergentagent.com").rstrip("/")
MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "test_database"

async def set_pro(email: str, pro: bool):
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    res = await db.users.update_one({"email": email}, {"$set": {"is_pro": pro}})
    print(f"Mongo update {email} is_pro={pro}: matched={res.matched_count}, modified={res.modified_count}")
    client.close()

async def delete_user(email: str):
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    res = await db.users.delete_one({"email": email})
    print(f"Mongo delete {email}: deleted={res.deleted_count}")
    client.close()

def register(email, password, name):
    r = requests.post(f"{BASE}/api/auth/register", json={"name": name, "email": email, "password": password})
    print(f"Register {email}: status={r.status_code}, body={r.text[:200]}")
    return r.status_code

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "create"
    email_file = "/tmp/pro_test_email.txt"
    if cmd == "create":
        rand = uuid.uuid4().hex[:8]
        email = f"qa_pgtest+pro_{rand}@example.com"
        password = "TestPass9!"
        register(email, password, "ProTester")
        asyncio.run(set_pro(email, True))
        with open(email_file, "w") as f:
            f.write(email + "\n" + password)
        print(f"CREATED: {email}")
    elif cmd == "cleanup":
        try:
            with open(email_file) as f:
                email = f.read().splitlines()[0]
        except FileNotFoundError:
            print("No email file to clean up"); return
        asyncio.run(delete_user(email))
        os.remove(email_file)

if __name__ == "__main__":
    main()
