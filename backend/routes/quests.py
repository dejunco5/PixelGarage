from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core.db import db
from core.deps import current_user
from services.quests import ensure_today, reroll_quest, local_hour
from services.notifications import notify_streak_risk

router = APIRouter()


class RerollRequest(BaseModel):
    cat: str


@router.get("/quests/today")
async def quests_today(user: dict = Depends(current_user)):
    fresh, state = await ensure_today(user)
    all_done = all(q.get("done") for q in state["quests"])
    streak = fresh.get("quest_streak") or {"count": 0, "last_date": None}
    # Late-in-the-day nudge (stored so it lands in the Notification Center too),
    # keyed off the user's LOCAL hour so it fires around their evening. Guarded by
    # a per-day flag in quest_state so clearing the notification doesn't make it
    # repopulate on the next home load (the dedupe row is gone once cleared).
    if (not user.get("is_guest") and not all_done and local_hour(user) >= 18
            and not state.get("risk_nudged")):
        await notify_streak_risk(user["user_id"], state["date"], int(streak.get("count") or 0))
        await db.users.update_one(
            {"user_id": user["user_id"]}, {"$set": {"quest_state.risk_nudged": True}}
        )
    return {
        "date": state["date"],
        "quests": state["quests"],
        "total_completed": int(fresh.get("total_quests_completed") or 0),
        "streak": streak,
        "reroll_used": bool(state.get("reroll_used")),
    }


@router.post("/quests/reroll")
async def quests_reroll(req: RerollRequest, user: dict = Depends(current_user)):
    res = await reroll_quest(user, req.cat)
    if res.get("error"):
        msgs = {
            "guest": "Sign up to reroll your quests.",
            "bad_cat": "Invalid quest category.",
            "used": "You've already rerolled this quest today.",
            "no_quest": "No quest to reroll.",
            "done": "You can't reroll a completed quest.",
        }
        raise HTTPException(status_code=400, detail=msgs.get(res["error"], "Reroll failed."))
    return res


@router.get("/quests/leaderboard")
async def quests_leaderboard(user: dict = Depends(current_user)):
    from core.cache import cached
    uid = user.get("user_id")

    async def _ranked():
        users = await db.users.find(
            {"is_guest": {"$ne": True}, "total_quests_completed": {"$gt": 0},
             "preferences.profileVisibility": {"$ne": "private"}},
            {"_id": 0, "user_id": 1, "name": 1, "picture": 1, "total_quests_completed": 1},
        ).to_list(20000)
        return sorted(
            users, key=lambda u: int(u.get("total_quests_completed") or 0), reverse=True
        )

    ranked = await cached("quests:leaderboard_ranked", 60, _ranked)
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
