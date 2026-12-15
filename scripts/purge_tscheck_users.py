"""Preview housekeeping: delete leftover tscheck test users (and everything they own) through the same
code path as Admin → Delete member, plus security/login rows of tscheck emails. Strictly these patterns."""
import asyncio
import re
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402
load_dotenv("/app/backend/.env")

USER_RE = re.compile(r"^tscheck-(member|admin|p11-plain)-.*@example\.com$")
LOG_RE = r"^tscheck-[0-9a-f]+@example\.com$"


async def main():
    from core.db import db
    from routes.admin import delete_user, AdminEmailRequest
    emails = [u["email"] for u in await db.users.find({"email": {"$regex": "^tscheck-"}}, {"email": 1}).to_list(1000)
              if USER_RE.match(u["email"])]
    totals = {"users": 0, "vehicles": 0, "routes": 0, "events": 0}
    for e in emails:
        r = await delete_user(AdminEmailRequest(email=e), admin={"user_id": "housekeeping"})
        totals["users"] += 1
        for k in ("vehicles", "routes", "events"):
            totals[k] += r[k]
    logs = {c: (await db[c].delete_many({"email": {"$regex": LOG_RE}})).deleted_count for c in ("security_events", "login_attempts")}
    await asyncio.sleep(16)  # late sweep scheduled per deleted user
    print("deleted:", totals, logs, "| tscheck users left:", await db.users.count_documents({"email": {"$regex": "tscheck"}}))

asyncio.run(main())
