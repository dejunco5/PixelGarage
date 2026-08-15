"""Secret Easter-egg app themes: hidden until a user's activity unlocks them.
Admins get all secret themes automatically; guests get none. Unlock state and
progress live per-account on the user document."""
from pydantic import BaseModel
from fastapi import APIRouter, Depends

from core.db import db
from core.deps import current_user
from services.users import user_is_admin
from services.notifications import notify
from holidays import active_holiday, HOLIDAYS, coverage_status

router = APIRouter()


@router.get("/holidays/active")
async def holidays_active():
    """The currently-active holiday (for auto-applying its theme + effect), or
    null. Public so unauthenticated/demo visitors also get the festive theming.
    Also returns the full catalogue so the Owner can preview any theme, plus
    date-table coverage status (a self-reminder to extend the tables)."""
    h = active_holiday()
    return {
        "active": ({"id": h["id"], "label": h["label"], "effect": h["effect"]} if h else None),
        "all": [{"id": x["id"], "label": x["label"], "effect": x["effect"], "region": x["region"]} for x in HOLIDAYS],
        "coverage": coverage_status(),
    }



# Ordered list of secret theme ids (must match frontend lib/themes.js).
SECRET_THEMES = ["neon", "pitlane", "blueprint", "trailblazer", "noir", "gameboy", "jgarage", "toybox"]

# label + how a real user unlocks it (surfaced only in the unlock notification).
THEME_META = {
    "neon": ("Neon Cruise", "You scanned a vehicle after dark — a proper night drive."),
    "pitlane": ("Pit Lane", "You've logged 50 km of routes. Pedal to the metal!"),
    "blueprint": ("Blueprint", "You pored over the specs of 10 vehicles — a true gearhead."),
    "trailblazer": ("Trailblazer", "You've spotted vehicles in 5 different places."),
    "noir": ("Getaway Car", "You found the secret input. Nicely done."),
    "gameboy": ("Retro Ride", "You've collected 8 vehicles. 8-bit unlocked!"),
    "jgarage": ("Cozy Garage", "You warmed up the garage from the home banner. Cozy!"),
    "toybox": ("Toy Box", "You scanned your first diecast — welcome to the toy box!"),
}

SPECS_UNLOCK = 10
PLACES_UNLOCK = 5
KM_UNLOCK = 50.0
COLLECT_UNLOCK = 8
DIECAST_UNLOCK = 1


async def _evaluate(user_id: str, progress: dict) -> set:
    """Return the set of secret theme ids whose unlock conditions are met."""
    unlocked = set()

    collected = await db.car_records.count_documents(
        {"user_id": user_id, "collected": {"$ne": False}}
    )
    if collected >= COLLECT_UNLOCK:
        unlocked.add("gameboy")

    diecast_n = await db.car_records.count_documents(
        {"user_id": user_id, "collected": {"$ne": False}, "vehicle_type": "Diecast"}
    )
    if diecast_n >= DIECAST_UNLOCK:
        unlocked.add("toybox")

    km_rows = await db.routes.aggregate([
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": None, "km": {"$sum": "$distance_km"}}},
    ]).to_list(1)
    if km_rows and (km_rows[0].get("km") or 0) >= KM_UNLOCK:
        unlocked.add("pitlane")

    place_rows = await db.car_records.aggregate([
        {"$match": {"user_id": user_id, "collected": {"$ne": False},
                    "lat": {"$ne": None}, "lng": {"$ne": None}}},
        {"$group": {"_id": {"lat": {"$round": ["$lat", 1]}, "lng": {"$round": ["$lng", 1]}}}},
        {"$count": "n"},
    ]).to_list(1)
    if place_rows and place_rows[0]["n"] >= PLACES_UNLOCK:
        unlocked.add("trailblazer")

    if int(progress.get("specs_views", 0)) >= SPECS_UNLOCK:
        unlocked.add("blueprint")
    if progress.get("night_scan"):
        unlocked.add("neon")
    if progress.get("konami"):
        unlocked.add("noir")
    if progress.get("garage_warmed"):
        unlocked.add("jgarage")
    return unlocked


class ThemeEvent(BaseModel):
    event: str = "sync"  # "sync" | "night_scan" | "konami" | "specs_view" | "warm_garage"


@router.get("/themes/unlocked")
async def themes_unlocked(user: dict = Depends(current_user)):
    if user_is_admin(user):
        return {"unlocked": list(SECRET_THEMES)}
    if user.get("is_guest"):
        return {"unlocked": []}
    u = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "unlocked_themes": 1})
    got = [t for t in ((u or {}).get("unlocked_themes") or []) if t in SECRET_THEMES]
    return {"unlocked": got}


@router.post("/themes/event")
async def themes_event(req: ThemeEvent, user: dict = Depends(current_user)):
    """Record a client-observed event and (re)evaluate secret-theme unlocks.
    Returns the full unlocked list plus any newly unlocked this call."""
    if user_is_admin(user):
        return {"unlocked": list(SECRET_THEMES), "newly": []}
    if user.get("is_guest"):
        return {"unlocked": [], "newly": []}

    uid = user["user_id"]
    u = await db.users.find_one(
        {"user_id": uid}, {"_id": 0, "unlocked_themes": 1, "secret_progress": 1}
    )
    progress = dict((u or {}).get("secret_progress") or {})
    already = set((u or {}).get("unlocked_themes") or [])

    if req.event == "night_scan":
        progress["night_scan"] = True
    elif req.event == "konami":
        progress["konami"] = True
    elif req.event == "warm_garage":
        progress["garage_warmed"] = True
    elif req.event == "specs_view":
        progress["specs_views"] = int(progress.get("specs_views", 0)) + 1

    await db.users.update_one({"user_id": uid}, {"$set": {"secret_progress": progress}})

    satisfied = await _evaluate(uid, progress)
    newly = [t for t in SECRET_THEMES if t in satisfied and t not in already]
    if newly:
        await db.users.update_one(
            {"user_id": uid}, {"$addToSet": {"unlocked_themes": {"$each": newly}}}
        )
        for tid in newly:
            label, body = THEME_META[tid]
            await notify(
                uid, "theme",
                f"Secret theme unlocked: {label}!",
                f"{body} Try it in Settings → Appearance.",
                "Palette",
                link="/settings",
                dedupe_key=f"theme:{tid}",
            )
    # Warming up the garage also earns the "Garage Whisperer" badge — recompute.
    if req.event == "warm_garage":
        try:
            from services.gamification import apply_badges
            await apply_badges(user)
        except Exception:
            pass
    return {"unlocked": sorted(already | satisfied), "newly": newly}
