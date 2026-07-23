"""One-off cleanup: remove the seeded demo account and all guest accounts
(and every document they own), leaving real users + the founder untouched.

Safe to run on preview OR production. It NEVER deletes:
  - the bootstrap/founder admin (BOOTSTRAP_ADMIN_EMAIL)
  - any real, non-guest, non-demo account

Usage (from /app/backend so it picks up the right .env):
    cd /app/backend && set -a && source .env && set +a && python /app/scripts/cleanup_demo_accounts.py
Add --dry-run to preview what would be deleted without changing anything.
"""
import asyncio
import os
import sys

from motor.motor_asyncio import AsyncIOMotorClient

# Legacy demo account email(s) that were auto-seeded for testing.
DEMO_EMAILS = {"demo@pixelgarage.app"}

# Collections that store per-user documents keyed by `user_id`.
USER_ID_COLLECTIONS = [
    "notifications", "car_records", "user_sessions", "reactions",
    "scan_jobs", "payment_transactions", "routes", "scan_events",
    "push_subscriptions", "event_checkins", "event_interest",
    "event_reports", "support_requests", "bug_reports",
]


async def main(dry_run: bool):
    client = AsyncIOMotorClient(os.environ["MONGO_URL"])
    db = client[os.environ["DB_NAME"]]

    founder = (os.environ.get("BOOTSTRAP_ADMIN_EMAIL") or "").lower().strip()

    # Target: the seeded demo account + every guest account. Never the founder.
    query = {
        "$or": [
            {"is_guest": True},
            {"email": {"$in": list(DEMO_EMAILS)}},
        ],
    }
    if founder:
        query = {"$and": [query, {"email": {"$ne": founder}}]}

    targets = await db.users.find(query, {"_id": 0, "user_id": 1, "email": 1}).to_list(None)
    target_ids = [t["user_id"] for t in targets]

    print(f"Founder (kept): {founder or '(none set)'}")
    print(f"Accounts to remove: {len(target_ids)}")
    for t in targets:
        print(f"  - {t['email']} ({t['user_id']})")
    if not target_ids:
        print("Nothing to clean up.")
        client.close()
        return

    for coll in USER_ID_COLLECTIONS:
        if coll not in await db.list_collection_names():
            continue
        n = await db[coll].count_documents({"user_id": {"$in": target_ids}})
        if not n:
            continue
        if dry_run:
            print(f"[dry-run] {coll}: would delete {n} docs")
        else:
            res = await db[coll].delete_many({"user_id": {"$in": target_ids}})
            print(f"{coll}: deleted {res.deleted_count} docs")

    # follows (if present) uses follower_id / following_id.
    if "follows" in await db.list_collection_names():
        fq = {"$or": [{"follower_id": {"$in": target_ids}}, {"following_id": {"$in": target_ids}}]}
        n = await db.follows.count_documents(fq)
        if n:
            if dry_run:
                print(f"[dry-run] follows: would delete {n} docs")
            else:
                res = await db.follows.delete_many(fq)
                print(f"follows: deleted {res.deleted_count} docs")

    # Finally, the accounts themselves.
    if dry_run:
        print(f"[dry-run] users: would delete {len(target_ids)} accounts")
    else:
        res = await db.users.delete_many({"user_id": {"$in": target_ids}})
        print(f"users: deleted {res.deleted_count} accounts")

    remaining = await db.users.count_documents({})
    print(f"Remaining users: {remaining}")
    client.close()


if __name__ == "__main__":
    asyncio.run(main("--dry-run" in sys.argv))
