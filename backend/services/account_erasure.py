import re

from core.db import db

# Per-user records not covered by the main purge lists.
_USER_ID_TRACES = (
    "notification_log", "moderation_appeals", "ai_rate_events", "email_changes",
    "known_devices", "alert_tokens", "mfa_challenges", "event_interest", "event_checkins", "event_photos", "event_photo_hearts", "comments", "comment_hearts",
    "notifications", "push_subscriptions", "event_reports", "email_verifications", "password_resets",
)


async def purge_event_reminders(event_ids):
    """Remove every member's notifications that link to these (deleted) events (indexed exact match)."""
    if not event_ids:
        return
    from core.config import APP_URL
    links = [f"{base}/events/{e}" for e in event_ids for base in ("", APP_URL)]
    await db.notifications.delete_many({"link": {"$in": links}})


async def _member_addresses(uid: str, email: str) -> set:
    """Every address the member used: current, pending, and old/new from email changes."""
    addrs = {email} if email else set()
    u = await db.users.find_one({"user_id": uid}, {"_id": 0, "email": 1, "pending_email": 1}) or {}
    addrs |= {u.get("email"), u.get("pending_email")}
    async for c in db.email_changes.find({"user_id": uid}, {"_id": 0}):
        addrs |= {c.get(k) for k in ("old_email", "new_email", "email")}
    return {a.lower() for a in addrs if a}


async def _recount_hearts(uid: str):
    """Before this member's hearts are erased, note what they hearted so totals can be recounted after."""
    photos = await db.event_photo_hearts.distinct("photo_id", {"user_id": uid})
    comments = await db.comment_hearts.distinct("comment_id", {"user_id": uid})
    return photos, comments


async def erase_account_traces(uid: str, email: str = ""):
    """Delete records that still identify a removed member (reports they filed, logs, appeals)."""
    from core.config import ADMIN_INBOX
    addrs = await _member_addresses(uid, email)
    hearted_photos, hearted_comments = await _recount_hearts(uid)
    own_photos = await db.event_photos.distinct("id", {"user_id": uid})
    from services.landmarks import drop_member_landmarks
    await drop_member_landmarks(uid)  # check-ins + photos, landmark counters re-synced
    from routes.landmark_suggestions import erase_member_suggestions
    await erase_member_suggestions(uid)  # suggestions go; approved landmarks stay, credited to a deleted member
    for coll in _USER_ID_TRACES:
        await db[coll].delete_many({"user_id": uid})
    from services.comments import purge_comments
    await purge_comments("event_photo", own_photos)  # their attendee photos on others' events
    await db.content_reports.delete_many({"reporter_id": uid})
    await db.user_blocks.delete_many({"$or": [{"blocker_id": uid}, {"blocked_id": uid}]})
    await db.notifications.delete_many({"actor_id": uid})  # alerts naming this member in others' lists
    for pid in hearted_photos:
        await db.event_photos.update_one({"id": pid}, {"$set": {"heart_count": await db.event_photo_hearts.count_documents({"photo_id": pid})}})
    for cid in hearted_comments:
        await db.comments.update_one({"id": cid}, {"$set": {"heart_count": await db.comment_hearts.count_documents({"comment_id": cid})}})
    # Queued/sent mail: drop mail to any of their addresses; blank admin forwards naming them.
    if addrs:
        await db.email_outbox.delete_many({"to": {"$in": list(addrs)}})
    await db.email_outbox.update_many(
        {"to": ADMIN_INBOX, "$or": [{"html": {"$regex": re.escape(uid)}}, {"text": {"$regex": re.escape(uid)}}]},
        {"$unset": {"html": "", "text": ""}, "$set": {"purged": True, "status": "erased"}},
    )


def schedule_late_sweep(uid: str, email: str = "", delay: float = 15.0):
    """Re-run the erasure shortly after deletion to catch writes that were already in flight."""
    import asyncio

    async def _later():
        await asyncio.sleep(delay)
        try:
            await erase_account_traces(uid, email)
            for coll in ("events", "car_records", "routes"):
                await db[coll].delete_many({"$or": [{"user_id": uid}, {"creator_id": uid}]})
        except Exception:
            pass
    asyncio.create_task(_later())
