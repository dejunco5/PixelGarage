"""Scheduled engagement notifications: Pro expiry reminders, a weekly recap,
and weekly leaderboard standings. Runs inside the always-on backend process
(no cron). Ticks daily; dedupe keys keep weekly items to once per ISO week.
"""
import asyncio
import logging
from datetime import datetime, timezone, timedelta

from core.db import db
from services.notifications import notify_pro, notify_digest, notify_leaderboard

logger = logging.getLogger("engagement")

FIRST_RUN_DELAY = 180  # seconds after boot
INTERVAL_SEC = 24 * 60 * 60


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
        {"is_guest": {"$ne": True}, "persona": {"$ne": True}}, {"_id": 0, "user_id": 1}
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
        {"is_guest": {"$ne": True}, "persona": {"$ne": True}, "total_quests_completed": {"$gt": 0}},
        {"_id": 0, "user_id": 1, "total_quests_completed": 1},
    ).to_list(20000)
    ranked = sorted(users, key=lambda x: int(x.get("total_quests_completed") or 0), reverse=True)
    for i, u in enumerate(ranked[:10]):
        await notify_leaderboard(u["user_id"], i + 1, dedupe_key=f"leaderboard:{week}")


async def _spotlights():
    """Weekly re-celebration: notify owners whose vehicles are currently in the
    community Rarest Finds or are the #1 Most Loved. Weekly dedupe keys inside
    the notify helpers make this fire at most once per ISO week per vehicle, so
    a car that re-enters a spotlight in a later week gets celebrated again."""
    from routes.community import (
        _rarest_rows, _top_hearts_items, maybe_notify_rarest, _maybe_notify_most_loved,
    )
    viewer = {"is_guest": False}
    for r in await _rarest_rows(6, viewer):
        await maybe_notify_rarest(r["id"])
    items = await _top_hearts_items(6, viewer)
    if items and items[0]["kind"] == "vehicle":
        await _maybe_notify_most_loved(items[0]["id"])


async def _run():
    for name, fn in (
        ("pro_expiry", _pro_expiry),
        ("digest", _weekly_digest),
        ("leaderboard", _leaderboard),
        ("spotlights", _spotlights),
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


def start_engagement_scheduler():
    try:
        asyncio.get_event_loop().create_task(_scheduler())
        logger.info("engagement scheduler started")
    except Exception as e:
        logger.error("could not start engagement scheduler: %s", e)
