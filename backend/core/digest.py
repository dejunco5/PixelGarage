"""Scheduled engagement notifications: Pro expiry reminders, a weekly recap,
and weekly leaderboard standings. Runs inside the always-on backend process
(no cron). Ticks daily; dedupe keys keep weekly items to once per ISO week.
"""
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

from core.db import db
from core.config import APP_URL
from services.notifications import notify_pro, notify_digest, notify_leaderboard, notify_event_reminder, notify_event_starting
from services.email import build_digest_html, send_email, _unsub_url

logger = logging.getLogger("engagement")

FIRST_RUN_DELAY = 180  # seconds after boot
INTERVAL_SEC = 24 * 60 * 60
CHECKIN_REMINDER_INTERVAL = 5 * 60  # fine-grained loop for "starting soon" nudges
CHECKIN_LOOKAHEAD = timedelta(minutes=15)

# Email digest: sends in the evening in each user's local timezone.
EMAIL_DIGEST_INTERVAL = 30 * 60      # loop cadence
EMAIL_DIGEST_HOUR = 18               # 6pm local
EMAIL_DIGEST_MAX_ITEMS = 15


async def _pro_expiry():
    now = datetime.now(timezone.utc)
    soon = now + timedelta(days=3)
    async for u in db.users.find(
        {"is_guest": {"$ne": True}, "pro_until": {"$gt": now.isoformat(), "$lte": soon.isoformat()}},
        {"_id": 0, "user_id": 1, "pro_until": 1},
    ):
        await notify_pro(u["user_id"], "expiring", dedupe_key=f"pro_expiring:{u['pro_until'][:10]}")

    ago = now - timedelta(days=2)
    async for u in db.users.find(
        {"is_guest": {"$ne": True}, "pro_until": {"$gt": ago.isoformat(), "$lte": now.isoformat()}},
        {"_id": 0, "user_id": 1, "pro_until": 1},
    ):
        await notify_pro(u["user_id"], "expired", dedupe_key=f"pro_expired:{u['pro_until'][:10]}")


async def _weekly_digest():
    now = datetime.now(timezone.utc)
    week = now.strftime("%G-W%V")
    since = (now - timedelta(days=7)).isoformat()
    users = await db.users.find(
        {"is_guest": {"$ne": True}}, {"_id": 0, "user_id": 1}
    ).to_list(20000)
    for u in users:
        uid = u["user_id"]
        rides = await db.car_records.count_documents(
            {"user_id": uid, "collected": {"$ne": False}, "created_at": {"$gte": since}}
        )
        routes = await db.routes.find(
            {"user_id": uid, "created_at": {"$gte": since}}, {"_id": 0, "distance_km": 1}
        ).to_list(2000)
        km = round(sum(float(r.get("distance_km") or 0) for r in routes), 1)
        if rides == 0 and not routes:
            continue
        await notify_digest(
            uid, {"rides": rides, "routes": len(routes), "km": km}, dedupe_key=f"digest:{week}"
        )


async def _leaderboard():
    now = datetime.now(timezone.utc)
    week = now.strftime("%G-W%V")
    users = await db.users.find(
        {"is_guest": {"$ne": True}, "total_quests_completed": {"$gt": 0}},
        {"_id": 0, "user_id": 1, "total_quests_completed": 1},
    ).to_list(20000)
    ranked = sorted(users, key=lambda x: int(x.get("total_quests_completed") or 0), reverse=True)
    for i, u in enumerate(ranked[:10]):
        await notify_leaderboard(u["user_id"], i + 1, dedupe_key=f"leaderboard:{week}")


async def _spotlights():
    """Weekly re-celebration + competition nudges. Celebrates owners whose
    vehicles are currently in the community Rarest Finds or are #1 Most Loved,
    and nudges owners who slipped out of Rarest Finds or sit just behind #1.
    Most Loved crown transitions (won / reclaimed / lost) are owned by
    _maybe_notify_most_loved (called here + on every heart). State is tracked in
    `spotlight_state`; weekly dedupe keys cap each nudge to once per ISO week."""
    from routes.community import (
        _rarest_rows, _top_hearts_items, maybe_notify_rarest,
        _maybe_notify_most_loved, _resolve_spotlight_owner,
    )
    from services.notifications import notify_rarest_dropped, notify_most_loved_closecall
    viewer = {"is_guest": False}
    week = datetime.now(timezone.utc).strftime("%G-W%V")

    # Previous rarest standings, read BEFORE any mutation.
    prev = await db.spotlight_state.find_one({"_id": "current"}) or {}
    prev_rare = set(prev.get("rarest_ids") or [])

    # Current rarest + celebrate current members.
    rare = await _rarest_rows(6, viewer)
    rare_ids = [r["id"] for r in rare]
    for r in rare:
        await maybe_notify_rarest(r["id"])

    # Current most loved; crown transitions handled inside _maybe_notify_most_loved.
    items = await _top_hearts_items(6, viewer)
    loved_vehicles = [it for it in items if it["kind"] == "vehicle"]
    loved_top_id = loved_vehicles[0]["id"] if loved_vehicles else None
    if loved_top_id:
        await _maybe_notify_most_loved(loved_top_id)

    # Slipped out of Rarest Finds.
    for vid in prev_rare - set(rare_ids):
        owner_id, label = await _resolve_spotlight_owner(vid)
        if owner_id:
            await notify_rarest_dropped(owner_id, label, vid, dedupe_key=f"rarest_out:{vid}:{week}")

    # Close call: current #2 within 2 hearts of #1.
    if len(loved_vehicles) >= 2:
        gap = int(loved_vehicles[0].get("hearts") or 0) - int(loved_vehicles[1].get("hearts") or 0)
        if gap <= 2:
            runner = loved_vehicles[1]["id"]
            owner_id, label = await _resolve_spotlight_owner(runner)
            if owner_id:
                await notify_most_loved_closecall(
                    owner_id, label, runner, gap, dedupe_key=f"loved_close:{runner}:{week}"
                )

    # Persist current rarest standings for next run's drop detection. Loved crown
    # state (loved_top_id + crown history) is owned by _maybe_notify_most_loved.
    await db.spotlight_state.update_one(
        {"_id": "current"},
        {"$set": {"rarest_ids": rare_ids, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )


async def _event_reminders():
    """Day-before reminder to everyone who marked Interested in an event whose
    NEXT occurrence starts within the next 24h (recurrence-aware). Dedupe per
    event+occurrence-day keeps it to once per occurrence."""
    from routes.events import _occurrence
    now = datetime.now(timezone.utc)
    soon = now + timedelta(hours=24)
    async for ev in db.events.find(
        {"status": "active"},
        {"_id": 0, "id": 1, "title": 1, "start_at": 1, "end_at": 1,
         "recurrence": 1, "recurrence_until": 1},
    ):
        next_start, _, is_past = _occurrence(ev, now)
        if is_past or not next_start:
            continue
        ns = datetime.fromisoformat(next_start.replace("Z", "+00:00"))
        if not (now < ns <= soon):
            continue
        day = next_start[:10]
        interested = await db.event_interest.distinct("user_id", {"event_id": ev["id"]})
        for uid in interested:
            await notify_event_reminder(
                uid, ev["id"], ev.get("title") or "An event",
                dedupe_key=f"event_reminder:{ev['id']}:{day}",
            )


async def _checkin_reminders():
    """~15-minute-before nudge to everyone who marked Interested, telling them
    to check in on arrival. Runs on a fast (5-min) loop; dedupe per event +
    occurrence-minute keeps it to once per occurrence."""
    from routes.events import _occurrence
    now = datetime.now(timezone.utc)
    horizon = now + CHECKIN_LOOKAHEAD
    floor = now - timedelta(minutes=5)
    async for ev in db.events.find(
        {"status": "active"},
        {"_id": 0, "id": 1, "title": 1, "start_at": 1, "end_at": 1,
         "recurrence": 1, "recurrence_until": 1},
    ):
        next_start, _, is_past = _occurrence(ev, now)
        if is_past or not next_start:
            continue
        ns = datetime.fromisoformat(next_start.replace("Z", "+00:00"))
        if not (floor < ns <= horizon):
            continue
        occ = next_start[:16]  # minute precision → unique per occurrence
        interested = await db.event_interest.distinct("user_id", {"event_id": ev["id"]})
        for uid in interested:
            await notify_event_starting(
                uid, ev["id"], ev.get("title") or "An event",
                dedupe_key=f"event_checkin_reminder:{ev['id']}:{occ}",
            )


async def _run():
    for name, fn in (
        ("pro_expiry", _pro_expiry),
        ("digest", _weekly_digest),
        ("leaderboard", _leaderboard),
        ("spotlights", _spotlights),
        ("event_reminders", _event_reminders),
    ):
        try:
            await fn()
        except Exception as e:
            logger.error("engagement %s failed: %s", name, e)


async def _scheduler():
    await asyncio.sleep(FIRST_RUN_DELAY)
    while True:
        await _run()
        await asyncio.sleep(INTERVAL_SEC)


async def _checkin_scheduler():
    await asyncio.sleep(FIRST_RUN_DELAY)
    while True:
        try:
            await _checkin_reminders()
        except Exception as e:
            logger.error("engagement checkin_reminders failed: %s", e)
        await asyncio.sleep(CHECKIN_REMINDER_INTERVAL)


async def _email_digests():
    """Send opt-in email digests of unread notifications. Daily fires in the
    user's local evening; weekly fires Sunday evening. Deduped per local day."""
    now = datetime.now(timezone.utc)
    manage_url = f"{APP_URL}/settings"
    cursor = db.users.find(
        {
            "is_guest": {"$ne": True},
            "email_verified": True,
            "preferences.emailDigest": {"$in": ["daily", "weekly"]},
        },
        {"_id": 0, "user_id": 1, "email": 1, "name": 1, "timezone": 1,
         "preferences": 1, "email_digest_last": 1},
    )
    async for u in cursor:
        email = u.get("email")
        if not email:
            continue
        cadence = (u.get("preferences") or {}).get("emailDigest")
        tzname = u.get("timezone") or "UTC"
        try:
            local = now.astimezone(ZoneInfo(tzname))
        except Exception:
            local = now.astimezone(ZoneInfo("UTC"))
        if local.hour != EMAIL_DIGEST_HOUR:
            continue
        if cadence == "weekly" and local.weekday() != 6:  # 6 = Sunday
            continue
        local_day = local.strftime("%Y-%m-%d")
        if u.get("email_digest_last") == local_day:
            continue  # already sent today
        items = await db.notifications.find(
            {"user_id": u["user_id"], "read": {"$ne": True}}, {"_id": 0, "title": 1, "body": 1, "created_at": 1}
        ).sort("created_at", -1).limit(EMAIL_DIGEST_MAX_ITEMS).to_list(EMAIL_DIGEST_MAX_ITEMS)
        if not items:
            # Nothing new — mark the day handled so we don't re-check every 30 min.
            await db.users.update_one({"user_id": u["user_id"]}, {"$set": {"email_digest_last": local_day}})
            continue
        html = build_digest_html(u.get("name") or "", cadence, items, email)
        ok = await send_email(
            email,
            f"Your PixelGarage {cadence} digest",
            html,
            headers={"List-Unsubscribe": f"<{_unsub_url(email)}>"},
        )
        if ok:
            await db.users.update_one({"user_id": u["user_id"]}, {"$set": {"email_digest_last": local_day}})


async def _email_digest_scheduler():
    await asyncio.sleep(FIRST_RUN_DELAY)
    while True:
        try:
            await _email_digests()
        except Exception as e:
            logger.error("engagement email_digests failed: %s", e)
        await asyncio.sleep(EMAIL_DIGEST_INTERVAL)


def start_engagement_scheduler():
    try:
        loop = asyncio.get_event_loop()
        loop.create_task(_scheduler())
        loop.create_task(_checkin_scheduler())
        loop.create_task(_email_digest_scheduler())
        logger.info("engagement scheduler started")
    except Exception as e:
        logger.error("could not start engagement scheduler: %s", e)
