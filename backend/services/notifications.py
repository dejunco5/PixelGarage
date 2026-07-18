"""Server-side notification store: badge unlocks, quest completions, streak
milestones, and community spotlight entries — so users can review events they
missed as a toast."""
import uuid
from datetime import datetime, timezone

from core.db import db

STREAK_MILESTONES = (3, 7, 14, 30, 50, 100)


async def notify(user_id, type, title, body, icon, link=None, dedupe_key=None):
    """Insert a notification for a user, skipping if dedupe_key already exists."""
    if not user_id:
        return
    if dedupe_key:
        existing = await db.notifications.find_one(
            {"user_id": user_id, "dedupe_key": dedupe_key}, {"_id": 1}
        )
        if existing:
            return
    await db.notifications.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "type": type,
        "title": title,
        "body": body,
        "icon": icon,
        "link": link,
        "read": False,
        "dedupe_key": dedupe_key,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })


async def notify_badges(user_id, new_badges):
    for b in (new_badges or []):
        await notify(
            user_id, "badge",
            f"Badge unlocked: {b['name']}",
            b.get("description") or "",
            b.get("icon") or "Award",
            link=f"/profile?badge={b['id']}",
            dedupe_key=f"badge:{b['id']}",
        )


async def notify_quests(user_id, completed, date):
    for q in (completed or []):
        link = "/scan" if q.get("cat") == "scan" else "/routes"
        await notify(
            user_id, "quest",
            "Daily quest complete!",
            q.get("text") or "",
            q.get("icon") or "Target",
            link=link,
            dedupe_key=f"quest:{date}:{q['id']}",
        )


async def notify_streak(user_id, count):
    if count in STREAK_MILESTONES:
        await notify(
            user_id, "streak",
            f"{count}-day quest streak!",
            f"You've completed both daily quests {count} days in a row. Keep it rolling!",
            "Flame",
            link="/profile",
            dedupe_key=f"streak:{count}",
        )


async def notify_streak_risk(user_id, date, streak_count):
    body = (
        f"Your {streak_count}-day streak is at risk — finish today's quests before midnight UTC."
        if streak_count > 0
        else "You still have daily quests to complete before midnight UTC."
    )
    await notify(
        user_id, "streak_risk",
        "Don't lose your streak!" if streak_count > 0 else "Daily quests waiting",
        body,
        "AlarmClock",
        link="/scan",
        dedupe_key=f"streak_risk:{date}",
    )


async def notify_spotlight(user_id, kind, make, model, vehicle_id):
    label = "Rarest Finds" if kind == "rarest" else "Most Loved"
    focus_kind = "rarest" if kind == "rarest" else "loved"
    await notify(
        user_id, "spotlight",
        f"Spotlight: {label}!",
        f"Your {make} {model} just entered the community's {label}.",
        "Gem" if kind == "rarest" else "Heart",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind={focus_kind}",
        dedupe_key=f"spotlight:{kind}:{vehicle_id}",
    )
