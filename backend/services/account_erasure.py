import re

from core.db import db

# Per-user records not covered by the main purge lists.
_USER_ID_TRACES = (
    "notification_log", "moderation_appeals", "ai_rate_events", "email_changes",
    "known_devices", "alert_tokens", "mfa_challenges", "event_interest", "event_checkins",
    "notifications", "push_subscriptions",
)


async def purge_event_reminders(event_ids):
    """Remove every member's notifications that link to these (deleted) events."""
    if not event_ids:
        return
    pattern = "^/events/(" + "|".join(re.escape(e) for e in event_ids) + r")(?:[/?#]|$)"
    await db.notifications.delete_many({"link": {"$regex": pattern}})


async def erase_account_traces(uid: str):
    """Delete records that still identify a removed member (reports they filed, logs, appeals)."""
    for coll in _USER_ID_TRACES:
        await db[coll].delete_many({"user_id": uid})
    await db.content_reports.delete_many({"reporter_id": uid})
