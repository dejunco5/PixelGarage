"""REQ-130 housekeeping (preview): delete the leftover tscheck-member-*@example.com test users and
everything they own, through the same code path as Admin → Delete member. Strictly that email pattern."""
import asyncio
import re
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402
load_dotenv("/app/backend/.env")

PATTERN = re.compile(r"^tscheck-member-[0-9a-f]+@example\.com$")


async def main():
    from core.db import db
    from routes.admin import delete_user, AdminEmailRequest
    emails = [u["email"] for u in await db.users.find({"email": {"$regex": r"^tscheck-member-"}}, {"email": 1}).to_list(1000)
              if PATTERN.match(u["email"])]
    print("matching users:", len(emails))
    totals = {"users": 0, "vehicles": 0, "routes": 0, "events": 0}
    for e in emails:
        r = await delete_user(AdminEmailRequest(email=e), admin={"user_id": "housekeeping"})
        totals["users"] += 1
        for k in ("vehicles", "routes", "events"):
            totals[k] += r[k]
    await asyncio.sleep(16)  # let the late sweep scheduled per user finish
    print("deleted:", totals, "| left:", await db.users.count_documents({"email": {"$regex": r"^tscheck-member-"}}))

asyncio.run(main())
