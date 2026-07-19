"""Unlockable Easter-egg profile avatars: hidden until a user's activity unlocks
them (mirrors secret themes). Admins get all automatically; guests get none.
Unlock state lives per-account on the user document (`unlocked_avatars`)."""
from fastapi import APIRouter, Depends

from core.db import db
from core.deps import current_user
from services.users import user_is_admin
from services.notifications import notify

router = APIRouter()

# Ordered list of Easter-egg avatar ids (must match frontend lib/avatars.js).
SECRET_AVATARS = ["prism", "monster", "phantom", "duck"]

# label + how a real user unlocks it (surfaced in the unlock notification).
AVATAR_META = {
    "prism": ("Prism Racer", "You collected one of every vehicle type — a true completionist!"),
    "monster": ("Trailhog", "You've logged 100 km of routes. Unstoppable!"),
    "phantom": ("Night Phantom", "You've collected 25 vehicles. The hunt goes on!"),
    "duck": ("Lucky Duck", "You spread the love with 25 reactions. Legend!"),
}

TYPES_UNLOCK = 15      # one of every canonical vehicle type
KM_UNLOCK = 100.0      # total route distance
COLLECT_UNLOCK = 25    # total collected vehicles
REACTIONS_UNLOCK = 25  # reactions given to the community


async def _evaluate(user_id: str) -> set:
    """Return the set of Easter-egg avatar ids whose unlock conditions are met."""
    unlocked = set()

    collected = await db.car_records.count_documents(
        {"user_id": user_id, "collected": {"$ne": False}}
    )
    if collected >= COLLECT_UNLOCK:
        unlocked.add("phantom")

    type_rows = await db.car_records.aggregate([
        {"$match": {"user_id": user_id, "collected": {"$ne": False}}},
        {"$group": {"_id": {"$ifNull": ["$vehicle_type", "Car"]}}},
        {"$count": "n"},
    ]).to_list(1)
    if type_rows and type_rows[0]["n"] >= TYPES_UNLOCK:
        unlocked.add("prism")

    km_rows = await db.routes.aggregate([
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": None, "km": {"$sum": "$distance_km"}}},
    ]).to_list(1)
    if km_rows and (km_rows[0].get("km") or 0) >= KM_UNLOCK:
        unlocked.add("monster")

    reactions = await db.reactions.count_documents({"user_id": user_id})
    if reactions >= REACTIONS_UNLOCK:
        unlocked.add("duck")

    return unlocked


@router.get("/avatars/unlocked")
async def avatars_unlocked(user: dict = Depends(current_user)):
    if user_is_admin(user):
        return {"unlocked": list(SECRET_AVATARS)}
    if user.get("is_guest"):
        return {"unlocked": []}
    u = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "unlocked_avatars": 1})
    got = [a for a in ((u or {}).get("unlocked_avatars") or []) if a in SECRET_AVATARS]
    return {"unlocked": got}


@router.post("/avatars/sync")
async def avatars_sync(user: dict = Depends(current_user)):
    """(Re)evaluate Easter-egg avatar unlocks. Returns the full unlocked list plus
    any newly unlocked this call (for a celebratory toast)."""
    if user_is_admin(user):
        return {"unlocked": list(SECRET_AVATARS), "newly": []}
    if user.get("is_guest"):
        return {"unlocked": [], "newly": []}

    uid = user["user_id"]
    u = await db.users.find_one({"user_id": uid}, {"_id": 0, "unlocked_avatars": 1})
    already = set((u or {}).get("unlocked_avatars") or [])
    satisfied = await _evaluate(uid)
    newly = [a for a in SECRET_AVATARS if a in satisfied and a not in already]
    if newly:
        await db.users.update_one(
            {"user_id": uid}, {"$addToSet": {"unlocked_avatars": {"$each": newly}}}
        )
        for aid in newly:
            label, body = AVATAR_META[aid]
            await notify(
                uid, "avatar",
                f"Secret avatar unlocked: {label}!",
                f"{body} Pick it in Edit profile → Special avatars.",
                "Sparkles",
                link="/profile",
                dedupe_key=f"avatar:{aid}",
            )
    return {"unlocked": sorted(already | satisfied), "newly": newly}
