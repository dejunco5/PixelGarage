from fastapi import APIRouter, Depends
from datetime import datetime, timezone

from core.db import db
from core.deps import current_user
from services.quests import ensure_today
from services.notifications import notify_streak_risk

router = APIRouter()


@router.get("/quests/today")
async def quests_today(user: dict = Depends(current_user)):
    fresh, state = await ensure_today(user)
    all_done = all(q.get("done") for q in state["quests"])
    streak = fresh.get("quest_streak") or {"count": 0, "last_date": None}
    # Late-in-the-day nudge (stored so it lands in the Notification Center too).
    if not user.get("is_guest") and not all_done and datetime.now(timezone.utc).hour >= 18:
        await notify_streak_risk(user["user_id"], state["date"], int(streak.get("count") or 0))
    return {
        "date": state["date"],
        "quests": state["quests"],
        "total_completed": int(fresh.get("total_quests_completed") or 0),
        "streak": streak,
    }


@router.get("/quests/leaderboard")
async def quests_leaderboard(user: dict = Depends(current_user)):
    uid = user.get("user_id")
    users = await db.users.find(
        {"is_guest": {"$ne": True}, "total_quests_completed": {"$gt": 0}},
        {"_id": 0, "user_id": 1, "name": 1, "picture": 1, "total_quests_completed": 1},
    ).to_list(5000)
    ranked = sorted(
        users, key=lambda u: int(u.get("total_quests_completed") or 0), reverse=True
    )
    top = [
        {"user_id": u.get("user_id"), "name": u.get("name") or "Anon",
         "picture": u.get("picture"), "value": int(u.get("total_quests_completed") or 0)}
        for u in ranked[:5]
    ]
    me = None
    for i, u in enumerate(ranked):
        if u.get("user_id") == uid:
            me = {"rank": i + 1, "value": int(u.get("total_quests_completed") or 0)}
            break
    return {"quests": top, "me": me}
