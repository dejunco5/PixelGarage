from fastapi import APIRouter, Depends

from core.db import db
from core.deps import current_user
from services.quests import ensure_today

router = APIRouter()


@router.get("/quests/today")
async def quests_today(user: dict = Depends(current_user)):
    fresh, state = await ensure_today(user)
    return {
        "date": state["date"],
        "quests": state["quests"],
        "total_completed": int(fresh.get("total_quests_completed") or 0),
        "streak": fresh.get("quest_streak") or {"count": 0, "last_date": None},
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
