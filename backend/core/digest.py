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
    """Weekly re-celebration + competition nudges. Celebrates owners whose
    vehicles are currently in the community Rarest Finds or are #1 Most Loved,
    and nudges owners who slipped out of Rarest Finds, lost the Most Loved crown,
    or sit just behind #1. State is tracked week-over-week in `spotlight_state`;
    weekly dedupe keys keep each nudge to at most once per ISO week per vehicle."""
    from routes.community import (
        _rarest_rows, _top_hearts_items, maybe_notify_rarest,
        _maybe_notify_most_loved, _resolve_spotlight_owner,
    )
    from services.notifications import (
        notify_rarest_dropped, notify_most_loved_overtaken, notify_most_loved_closecall,
    )
    viewer = {"is_guest": False}
    week = datetime.now(timezone.utc).strftime("%G-W%V")

    # Current standings.
    rare = await _rarest_rows(6, viewer)
    rare_ids = [r["id"] for r in rare]
    for r in rare:
        await maybe_notify_rarest(r["id"])

    items = await _top_hearts_items(6, viewer)
    loved_vehicles = [it for it in items if it["kind"] == "vehicle"]
    loved_top_id = loved_vehicles[0]["id"] if loved_vehicles else None
    if loved_top_id:
        await _maybe_notify_most_loved(loved_top_id)

    # Previous standings (single rolling state doc).
    prev = await db.spotlight_state.find_one({"_id": "current"}) or {}
    prev_rare = set(prev.get("rarest_ids") or [])
    prev_loved_top = prev.get("loved_top_id")

    # Slipped out of Rarest Finds.
    for vid in prev_rare - set(rare_ids):
        owner_id, label = await _resolve_spotlight_owner(vid)
        if owner_id:
            await notify_rarest_dropped(owner_id, label, vid, dedupe_key=f"rarest_out:{vid}:{week}")

    # Lost the Most Loved crown (previous #1 is no longer #1).
    if prev_loved_top and prev_loved_top != loved_top_id:
        owner_id, label = await _resolve_spotlight_owner(prev_loved_top)
        if owner_id:
            await notify_most_loved_overtaken(
                owner_id, label, prev_loved_top, dedupe_key=f"loved_out:{prev_loved_top}:{week}"
            )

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

    # Persist current standings for next run's comparison.
    await db.spotlight_state.update_one(
        {"_id": "current"},
        {"$set": {
            "rarest_ids": rare_ids,
            "loved_top_id": loved_top_id,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }},
        upsert=True,
    )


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
