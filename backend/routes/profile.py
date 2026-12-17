import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Depends, Request, Response
from pydantic import BaseModel, Field

import auth as auth_mod
from core.filters import search_words
from core.db import db
from services.reactions import drop_user_reactions
from core.deps import current_user, optional_user
from models.schemas import ProfileUpdate, SettingsUpdate, TimezoneUpdate, GeminiKeyUpdate
from services.users import public_user, user_is_admin, user_is_supporter, user_is_owner, SAFE_USER_PROJECTION
from services.byok import byok, validate_gemini_key
from services.gamification import _record_rarities
from services.rarity import rarity_from_record
from services.vehicle_types import REAL_ONLY
from core.feeds import HIDDEN_VISIBILITY
from services.leveling import level_info, compute_xp, level_from_xp, TIER_XP
from badges import BADGES, badge_progress, spotting_streak
from services.streaks import quest_streak_current

router = APIRouter()


@router.post("/profile/timezone")
async def set_timezone(req: TimezoneUpdate, user: dict = Depends(current_user)):
    """Store the user's IANA timezone so daily quests and streaks reset on their
    local day. `manual`=user picked it in Settings (auto-detect won't override).
    `reset`=switch back to browser auto-detect. Guests are ignored."""
    if user.get("is_guest"):
        return {"ok": False}
    tz = req.timezone.strip()
    try:
        ZoneInfo(tz)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid timezone.")
    # Auto-detect (not manual, not reset) must not overwrite a manual choice.
    if not req.manual and not req.reset and user.get("timezone_manual"):
        return {"ok": True, "timezone": user.get("timezone"), "manual": True}
    manual = bool(req.manual) and not req.reset
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"timezone": tz, "timezone_manual": manual}},
    )
    return {"ok": True, "timezone": tz, "manual": manual}


def _validate_picture_ref(pic, user):
    """Allow only app avatar presets, our own media URLs, the user's existing
    (unchanged) value, or empty. Rejects arbitrary attacker-supplied URLs."""
    if pic in (None, ""):
        return None
    if not isinstance(pic, str):
        raise HTTPException(status_code=400, detail="Invalid avatar.")
    if pic == (user.get("picture") or ""):
        return pic
    if pic.startswith("/avatars/") or pic.startswith("/api/media/") or pic.startswith("pixelgarage/"):
        return pic
    raise HTTPException(status_code=400, detail="Invalid avatar.")


_UNLOCK_FRAMES = {"prism", "monster", "phantom", "duck"}


def _frame_allowed(frame, user):
    """Whether this user may equip the given avatar frame. Admins get all."""
    if user_is_admin(user):
        return True
    if frame == "owner":
        return user_is_owner(user)
    if frame == "admin":
        return user_is_admin(user)
    if frame == "supporter":
        return user_is_supporter(user)
    if frame in _UNLOCK_FRAMES:
        return frame in set(user.get("unlocked_avatars") or [])
    return False


async def passport_card(user_id: str) -> dict:
    """Profile Passport card (Phase 27): counts plus the 3 latest stamps. Private profiles never reach the public
    payload (it returns early), so others never see a private member's card."""
    from routes.landmarks import passport_summary
    return await passport_summary(user_id, latest=3)


async def _rarest_vehicles(user_id: str, public: bool = False, limit: int = 3) -> list:
    """The member's highest AI-rated collected real vehicles, rarest then newest (excludes toys,
    fictional and never-rated vehicles; `public` drops private ones). Small card payloads."""
    docs = await db.car_records.find(
        {"user_id": user_id, "collected": {"$ne": False},
         **REAL_ONLY, "rarity_score": {"$ne": None},
         **({"visibility": {"$nin": HIDDEN_VISIBILITY}} if public else {}),
         "$or": [{"sprite_image": {"$nin": [None, ""]}}, {"original_image": {"$nin": [None, ""]}}]},
        {"_id": 0, "id": 1, "make": 1, "model": 1, "year": 1, "vehicle_type": 1,
         "sprite_image": 1, "original_image": 1, "rarity_score": 1, "rarity_reason": 1},
    ).sort([("rarity_score", -1), ("created_at", -1)]).to_list(limit * 3)
    out = []
    for doc in docs:
        rar = rarity_from_record(doc)
        if rar:
            out.append({
                "id": doc.get("id"), "make": doc.get("make"), "model": doc.get("model"),
                "year": doc.get("year"), "sprite_image": doc.get("sprite_image"),
                "original_image": doc.get("original_image"), "rarity": rar,
            })
    return out[:limit]


@router.get("/profile")
async def get_profile(user: dict = Depends(current_user)):
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "make": 1, "model": 1, "vehicle_type": 1, "color": 1, "livery": 1,
         "traits": 1, "owned": 1, "is_toy": 1, "is_fictional": 1, "lat": 1, "lng": 1, "created_at": 1,
         "art_style": 1, "sprite_status": 1, "sprite_image": 1, "rarity_score": 1, "rarity_reason": 1},
    ).to_list(20000)
    known = [r for r in records if str(r.get("make", "")).lower() not in ("", "unknown")]
    # Toys and fictional vehicles keep their own badge tracks, not the real-vehicle
    # collecting stats — same exclusion as badges.py's type/make/model badges.
    known_real = [r for r in known if not (r.get("is_toy") or r.get("is_fictional"))]
    unique_makes = {str(r.get("make", "")).strip().lower() for r in known_real}
    unique_models = {
        (str(r.get("make", "")).strip().lower(), str(r.get("model", "")).strip().lower())
        for r in known_real
    }
    vehicle_types = {
        str(r.get("vehicle_type") or "").strip()
        for r in records
        if str(r.get("vehicle_type") or "").strip()
    }
    routes = await db.routes.find(
        {"user_id": user["user_id"]}, {"_id": 0, "distance_km": 1}
    ).to_list(None)
    total_distance_km = sum((r.get("distance_km") or 0) for r in routes)
    from services.gamification import award_style_golds, looks_ever_used
    earned = await award_style_golds(user)
    earned_at = user.get("badge_earned_at") or {}
    badge_source = user.get("badge_source") or {}
    quests_completed = int(user.get("total_quests_completed") or 0)
    events_created = await db.events.count_documents(
        {"creator_id": user["user_id"], "status": {"$ne": "hidden"}}
    )
    checkins = await db.event_checkins.count_documents({"user_id": user["user_id"]})
    rarities = await _record_rarities(records)
    photo_meets = len(await db.event_photos.distinct("event_id", {"user_id": user["user_id"]}))
    from services.comments import badge_metrics
    n_comments, comment_hearts = await badge_metrics(user["user_id"])
    prog = badge_progress(records, routes, quests_completed, events_created, checkins, rarities, int(user.get("quest_streak_best") or 0),
                          photo_meets, n_comments, comment_hearts, tz=user.get("timezone"), looks_used=looks_ever_used(user))
    from badges import landmark_progress
    prog.update(landmark_progress(await db.landmark_checkins.find(
        {"user_id": user["user_id"]}, {"_id": 0, "landmark_id": 1, "category": 1, "country": 1, "continent": 1}).to_list(20000),
        await db.landmarks.distinct("id", {"hidden": True})))
    spot = spotting_streak(records, user.get("timezone"))
    badges = [{**b, "earned": b["id"] in earned, "earned_at": earned_at.get(b["id"]), "source": badge_source.get(b["id"]), "progress": prog.get(b["id"])} for b in BADGES]
    # One-time XP backfill for existing users (computed from data already fetched).
    xp_stored = user.get("xp")
    if xp_stored is None:
        tier_by_id = {b["id"]: b.get("tier") for b in BADGES}
        badge_xp = sum(TIER_XP.get(tier_by_id.get(bid), 40) for bid in earned)
        xp_stored = compute_xp(records, routes, quests_completed, events_created, checkins, rarities, badge_xp)
        await db.users.update_one(
            {"user_id": user["user_id"]},
            {"$set": {"xp": xp_stored, "level": level_from_xp(xp_stored)}},
        )

    return {
        "user": public_user(user),
        "level": level_info(xp_stored or 0),
        "stats": {
            "total_scans": len(known),
            "total_captures": len(records),
            "unique_makes": len(unique_makes),
            "unique_models": len(unique_models),
            "vehicle_types": len(vehicle_types),
            "routes_logged": len(routes),
            "distance_km": total_distance_km,
            "badges_earned": len(earned),
            "badges_total": len(BADGES),
            "quests_completed": quests_completed,
            "quest_streak": quest_streak_current(user),
            "quest_streak_best": int(user.get("quest_streak_best") or 0),
            "spotting_streak": spot["current"],
            "spotting_streak_best": spot["best"],
            "spotting_today_done": spot["today_done"],
        },
        "badges": badges,
        "rarest_vehicles": await _rarest_vehicles(user["user_id"]),
        "passport": await passport_card(user["user_id"]),
    }


@router.put("/profile")
async def update_profile(req: ProfileUpdate, user: dict = Depends(current_user)):
    updates = {}

    # Email change requires current-password verification (email accounts only).
    if req.email is not None:
        new_email = req.email.lower().strip()
        if new_email != (user.get("email") or "").lower():
            full = await db.users.find_one({"user_id": user["user_id"]})
            if user.get("auth_provider") != "email" or not full or not full.get("password_hash"):
                raise HTTPException(
                    status_code=400,
                    detail="Email can only be changed on password-based accounts.",
                )
            if not req.current_password or not await auth_mod.verify_password(
                req.current_password, full["password_hash"]
            ):
                raise HTTPException(status_code=403, detail="Incorrect password.")
            from core.config import BOOTSTRAP_ADMIN_EMAIL
            existing = await db.users.find_one({"email": new_email})
            if (existing and existing.get("user_id") != user["user_id"]) or new_email == BOOTSTRAP_ADMIN_EMAIL:
                raise HTTPException(status_code=409, detail="That email is already in use.")
            # Not applied yet: the new address must be confirmed first.
            from services.email_change import start_email_change
            await start_email_change(full, new_email)

    if req.name is not None:
        name = req.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Driver name cannot be empty.")
        from services.ai import moderate_user_text, moderation_error
        allowed, reason = await moderate_user_text(
            name, "That display name isn't allowed. Please choose another."
        )
        if not allowed:
            raise moderation_error("name", reason)
        updates["name"] = name
        updates["name_words"] = search_words(name)
    if req.picture is not None:
        # Custom avatar uploads arrive as base64 data URLs; validate + push them to
        # object storage so the (denormalized-onto-every-scan) picture stays a tiny
        # URL. Non-data values must be an app preset / our media URL (SEC-003/P3).
        pic = req.picture
        if isinstance(pic, str) and pic.startswith("data:"):
            from services.images import validate_image
            validate_image(pic, "avatar")
            from services.ai import moderate_image_or_raise
            await moderate_image_or_raise(pic, "avatar")
            from services.storage import store_value
            pic = await store_value(f"avatars/{user['user_id']}", pic)
        else:
            pic = _validate_picture_ref(pic, user)
        updates["picture"] = pic
    if req.bio is not None:
        bio = req.bio.strip()
        if bio:
            from services.ai import moderate_user_text, moderation_error
            allowed, reason = await moderate_user_text(
                bio, "That bio isn't allowed. Please edit it and try again."
            )
            if not allowed:
                raise moderation_error("bio", reason)
        updates["bio"] = bio
    if req.dream_car is not None:
        dc = req.dream_car.model_dump()
        dc_text = " / ".join(str(dc[k]).strip() for k in ("make", "model") if (dc.get(k) or "").strip())
        if dc_text:
            from services.ai import moderate_user_text, moderation_error
            allowed, reason = await moderate_user_text(
                dc_text, "That dream car isn't allowed. Please edit it and try again."
            )
            if not allowed:
                raise moderation_error("dream_car", reason)
        updates["dream_car"] = dc
    if req.dream_ride is not None:
        ride = req.dream_ride.strip()
        if ride:
            from services.ai import moderate_profile_text, moderation_error
            allowed, reason = await moderate_profile_text(ride)
            if not allowed:
                raise moderation_error("dream_ride", reason)
        updates["dream_ride"] = ride or None
    if req.home_location is not None:
        home = req.home_location.model_dump()
        if (home.get("name") or "").strip():
            from services.ai import moderate_user_text, moderation_error
            allowed, reason = await moderate_user_text(
                home["name"].strip(), "That home area name isn't allowed. Please edit it and try again."
            )
            if not allowed:
                raise moderation_error("home_location", reason)
        updates["home_location"] = home

    if req.avatar_frame is not None:
        frame = (req.avatar_frame or "").strip()
        if frame and not _frame_allowed(frame, user):
            raise HTTPException(status_code=400, detail="You haven't unlocked that frame.")
        updates["avatar_frame"] = frame or None

    if updates:
        await db.users.update_one({"user_id": user["user_id"]}, {"$set": updates})
        # Propagate name/avatar changes to all of this user's scans (feed/garage/map).
        propagate = {}
        if "name" in updates:
            propagate["user_name"] = updates["name"]
        if "picture" in updates:
            propagate["user_picture"] = updates["picture"]
        if "avatar_frame" in updates:
            propagate["user_avatar_frame"] = updates["avatar_frame"]
        if propagate:
            uid = user["user_id"]
            await db.car_records.update_many({"user_id": uid}, {"$set": propagate})
            await db.routes.update_many({"user_id": uid}, {"$set": propagate})
            await db.event_checkins.update_many({"user_id": uid}, {"$set": propagate})
            await db.comments.update_many({"user_id": uid}, {"$set": propagate})
            await db.event_photos.update_many({"user_id": uid}, {"$set": propagate})
            # Events denormalize the host under creator_* field names.
            ev_prop = {}
            if "name" in updates:
                ev_prop["creator_name"] = updates["name"]
            if "picture" in updates:
                ev_prop["creator_picture"] = updates["picture"]
            if "avatar_frame" in updates:
                ev_prop["creator_avatar_frame"] = updates["avatar_frame"]
            await db.events.update_many({"creator_id": uid}, {"$set": ev_prop})
        # Remove the replaced avatar file — only if it was this user's own upload.
        old_pic = user.get("picture")
        if "picture" in updates and old_pic and old_pic != updates["picture"]:
            from services.storage import path_from_value, delete_values, app_prefix_of
            old_path = path_from_value(old_pic) or ""
            prefix = app_prefix_of(old_path)
            if prefix and old_path.startswith(f"{prefix}/avatars/{user['user_id']}/"):
                await delete_values([old_pic])

    fresh = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
    return public_user(fresh)


@router.get("/users/{user_id}/public")
async def public_profile(user_id: str, _: dict = Depends(optional_user)):
    u = await db.users.find_one({"user_id": user_id}, SAFE_USER_PROJECTION)
    if not u:
        raise HTTPException(status_code=404, detail="Driver not found")
    if u.get("is_locked"):
        raise HTTPException(status_code=404, detail="Driver not found")
    prefs = u.get("preferences") or {}
    visibility = prefs.get("profileVisibility") or "public"
    viewer_id = _.get("user_id")
    # Private profiles are visible only to the owner and admins; everyone else
    # gets a minimal card (name + avatar) rather than the full profile.
    if visibility == "private" and viewer_id != user_id and not user_is_admin(_):
        return {
            "user_id": user_id,
            "name": u.get("name"),
            "picture": u.get("picture"),
            "is_private": True,
        }
    earned = set(u.get("earned_badges", []))
    badges = [b for b in BADGES if b["id"] in earned]
    records = await db.car_records.find(
        {"user_id": user_id, "collected": {"$ne": False}}, {"_id": 0, "make": 1}
    ).to_list(1000)
    known = [
        r for r in records
        if str(r.get("make", "")).lower() not in ("", "unknown", "none")
    ]
    owned_vehicles = await db.car_records.find(
        {"user_id": user_id, "collected": {"$ne": False}, "owned": True,
         **({} if viewer_id == user_id else {"visibility": {"$nin": HIDDEN_VISIBILITY}}),
         "$or": [{"sprite_image": {"$nin": [None, ""]}}, {"original_image": {"$nin": [None, ""]}}]},
        {"_id": 0, "id": 1, "make": 1, "model": 1, "sprite_image": 1, "original_image": 1},
    ).sort("created_at", -1).limit(60).to_list(60)
    home = u.get("home_location")
    # Home area name is opt-in on the public profile (privacy by default).
    show_home = bool((u.get("preferences") or {}).get("showHomeOnProfile"))
    home_out = {"name": home.get("name")} if (show_home and home and home.get("name")) else None
    routes_logged = await db.routes.count_documents({"user_id": user_id})
    followers_count = await db.follows.count_documents({"following_id": user_id})
    following_count = await db.follows.count_documents({"follower_id": user_id})
    is_following = bool(
        viewer_id and viewer_id != user_id
        and await db.follows.find_one(
            {"follower_id": viewer_id, "following_id": user_id}, {"_id": 1}
        )
    )
    return {
        "user_id": user_id,
        "name": u.get("name"),
        "picture": u.get("picture"),
        "avatar_frame": u.get("avatar_frame"),
        "bio": u.get("bio"),
        "level": level_info(u.get("xp") or 0),
        "is_admin": user_is_admin(u),
        "is_owner": user_is_owner(u),
        "is_supporter": user_is_supporter(u),
        "dream_car": u.get("dream_car"),
        "dream_ride": u.get("dream_ride"),
        "home_location": home_out,
        "created_at": u.get("created_at"),
        "badges": badges,
        "total_collected": len(known),
        "routes_logged": routes_logged,
        "owned_vehicles": owned_vehicles,
        "followers_count": followers_count,
        "following_count": following_count,
        "is_following": is_following,
        "rarest_vehicles": await _rarest_vehicles(user_id, public=True),
        "passport": await passport_card(user_id),
        "is_private": False,
        "profile_visibility": visibility,
    }


@router.get("/badges")
async def list_badges():
    return BADGES


@router.put("/settings")
async def update_settings(req: SettingsUpdate, user: dict = Depends(current_user)):
    prefs = dict(user.get("preferences") or {})
    incoming = req.model_dump(exclude_none=True)
    prefs.update(incoming)
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"preferences": prefs}})
    if "profileVisibility" in incoming:
        # Umbrella: a private profile lists its vehicles and routes as Unlisted (own settings kept).
        flag = {"$set": {"owner_private": incoming["profileVisibility"] == "private"}}
        await db.car_records.update_many({"user_id": user["user_id"]}, flag)
        await db.routes.update_many({"user_id": user["user_id"]}, flag)
        await db.art_renders.update_many({"user_id": user["user_id"]}, flag)
        lm_flag = {"$set": {"user_private": incoming["profileVisibility"] == "private"}}
        await db.landmark_checkins.update_many({"user_id": user["user_id"]}, lm_flag)
        await db.landmark_photos.update_many({"user_id": user["user_id"]}, lm_flag)
        await db.landmark_suggestions.update_many({"user_id": user["user_id"]}, lm_flag)
        await db.landmarks.update_many({"creator_id": user["user_id"]}, {"$set": {"creator_private": lm_flag["$set"]["user_private"]}})
    return {"preferences": prefs}


@router.post("/account/export")
async def start_export(user: dict = Depends(current_user)):
    from services import data_export
    job, current = await data_export.start(user)
    if not job:
        raise HTTPException(status_code=429, detail={
            "code": "export_limit",
            "message": "You can export your data once a day. Your latest export is still available below, or try again later.",
            "export": data_export.public(current),
        })
    return data_export.public(job)


@router.get("/account/export")
async def export_status(user: dict = Depends(current_user)):
    from services import data_export
    return data_export.public(await data_export.latest(user["user_id"]))


@router.get("/account/export/{job_id}/download")
async def download_export(job_id: str, user: dict = Depends(current_user)):
    from fastapi.responses import StreamingResponse
    from services import data_export
    job = await data_export.latest(user["user_id"])
    if not job or job["id"] != job_id or job["status"] != "ready":
        raise HTTPException(status_code=404, detail="This export isn't available. Please start a new one.")
    from core.executors import run_io
    if not await run_io(data_export.object_exists_sync, user["user_id"], job_id):
        await data_export._expire(job, free_slot=True)
        raise HTTPException(status_code=404, detail="This export is no longer available. Please start a new one.")
    stamp = job["created_at"].strftime("%Y-%m-%d")
    headers = {"Content-Disposition": f'attachment; filename="pixelgarage-export-{stamp}.zip"',
               "Cache-Control": "no-store"}
    if job.get("size"):
        headers["Content-Length"] = str(job["size"])
    return StreamingResponse(data_export.open_stream(user["user_id"], job_id), media_type="application/zip", headers=headers)


async def _reset_data(uid: str) -> dict:
    """Delete all of a user's content — vehicles, routes and events (plus their
    photos/sprites, check-ins, interest and reactions)."""
    vehicle_docs = [d async for d in db.car_records.find(
        {"user_id": uid}, {"_id": 0, "id": 1, "original_image": 1, "sprite_image": 1, "sprite_draft": 1, "draft_prev": 1, "share_id": 1})]
    vehicle_ids = [d["id"] for d in vehicle_docs]
    event_covers = [d.get("cover_image") async for d in db.events.find({"creator_id": uid}, {"_id": 0, "cover_image": 1})]
    route_ids = [d["id"] async for d in db.routes.find({"user_id": uid}, {"_id": 0, "id": 1})]
    event_ids = [d["id"] async for d in db.events.find({"creator_id": uid}, {"_id": 0, "id": 1})]

    res_v = await db.car_records.delete_many({"user_id": uid})
    from services.comments import purge_comments
    await purge_comments("vehicle", vehicle_ids)
    from services.storage import delete_values
    from routes.share import purge_share_renders
    await delete_values([v for d in vehicle_docs for v in (d.get("original_image"), d.get("sprite_image"), d.get("sprite_draft"), d.get("draft_prev"))] + event_covers)
    _owner = await db.users.find_one({"user_id": uid}, {"_id": 0, "garage_share_id": 1}) or {}
    _keys = [f"polaroid:{d['share_id']}" for d in vehicle_docs if d.get("share_id")]
    if _owner.get("garage_share_id"):
        _keys.append(f"collage:{_owner['garage_share_id']}")
    await purge_share_renders({"$or": [{"user_id": uid}, {"key": {"$in": _keys}}]})
    res_r = await db.routes.delete_many({"user_id": uid})
    from routes.event_photos import purge_event_photos
    for eid in event_ids:
        await purge_event_photos(eid)  # attendees' photos + files on this host's events
    res_e = await db.events.delete_many({"creator_id": uid})
    await purge_comments("route", route_ids)
    await purge_comments("event", event_ids)
    await db.scan_events.delete_many({"user_id": uid})
    if event_ids:
        await db.event_interest.delete_many({"event_id": {"$in": event_ids}})
        await db.event_checkins.delete_many({"event_id": {"$in": event_ids}})
        await db.event_reports.delete_many({"event_id": {"$in": event_ids}})
        from services.account_erasure import purge_event_reminders
        await purge_event_reminders(event_ids)
    target_ids = vehicle_ids + route_ids + event_ids
    if target_ids:
        await db.reactions.delete_many({"target_id": {"$in": target_ids}})
        await db.content_reports.delete_many({"target_id": {"$in": target_ids}})
    return {"vehicles": res_v.deleted_count, "routes": res_r.deleted_count, "events": res_e.deleted_count}


async def _reset_progress(uid: str):
    """Wipe earned progress — badges, XP/level, quest streaks & completions,
    hunts, spotlight hits and secret progress."""
    await db.event_checkins.delete_many({"user_id": uid})
    await db.art_renders.delete_many({"user_id": uid})
    await db.users.update_one(
        {"user_id": uid},
        {
            "$set": {
                "earned_badges": [],
                "xp": 0,
                "level": level_from_xp(0),
                "total_quests_completed": 0,
                "rare_quests_completed": 0,
                "hunts_completed": 0,
                "spotlight_hits": 0,
                "quest_streak": {"count": 0, "last_date": None},
                "quest_streak_best": 0,
            },
            "$unset": {"quest_state": "", "secret_progress": ""},
        },
    )


@router.post("/account/reset-data")
async def reset_data(user: dict = Depends(current_user)):
    """Delete all of the user's content. Account + progress kept."""
    return {"deleted": await _reset_data(user["user_id"])}


@router.post("/account/reset-progress")
async def reset_progress(user: dict = Depends(current_user)):
    """Wipe earned progress. Vehicles/routes/events are kept.
    (Badges/XP derived from content you keep may re-accrue as you use the app.)"""
    await _reset_progress(user["user_id"])
    return {"reset": True}


@router.post("/account/start-fresh")
async def start_fresh(user: dict = Depends(current_user)):
    """Full clean slate: delete all content, wipe progress, and replay the
    new-user welcome flow (onboarded -> false)."""
    uid = user["user_id"]
    deleted = await _reset_data(uid)
    await _reset_progress(uid)
    await db.users.update_one({"user_id": uid}, {"$set": {"onboarded": False}, "$unset": {"tips_seen": ""}})
    return {"deleted": deleted, "reset": True, "onboarded": False}


@router.delete("/account")
async def delete_account(request: Request, response: Response, user: dict = Depends(current_user)):
    uid = user["user_id"]
    email = (user.get("email") or "").lower().strip()
    # Purge every trace of this user: scans (photos + sprites), routes, quota events,
    # sessions, and the account itself.
    from services.storage import delete_user_media
    from routes.share import purge_share_renders
    share_ids = await db.car_records.distinct("share_id", {"user_id": uid, "share_id": {"$ne": None}})
    keys = [f"polaroid:{s}" for s in share_ids]
    if user.get("garage_share_id"):
        keys.append(f"collage:{user['garage_share_id']}")
    await purge_share_renders({"$or": [{"user_id": uid}, {"key": {"$in": keys}}]})
    await _reset_data(uid)
    await delete_user_media(uid)
    await db.car_records.delete_many({"user_id": uid})
    await db.routes.delete_many({"user_id": uid})
    await db.scan_events.delete_many({"user_id": uid})
    await drop_user_reactions(uid)  # also fixes heart_count on everything they hearted (Phase 19)
    for coll in ("event_checkins", "event_interest", "notifications",
                 "push_subscriptions", "email_changes", "email_verifications",
                 "password_resets", "mfa_challenges", "scan_jobs", "data_exports"):
        await db[coll].delete_many({"user_id": uid})
    await db.follows.delete_many({"$or": [{"follower_id": uid}, {"following_id": uid}]})
    await db.user_sessions.delete_many({"user_id": uid})
    await db.known_devices.delete_many({"user_id": uid})
    await db.alert_tokens.delete_many({"user_id": uid})
    if email:
        await db.login_attempts.delete_many({"$or": [{"email": email}, {"identifier": {"$regex": f"^[^:]*:{re.escape(email)}$"}}]})
        await db.login_attempts.delete_many({"identifier": f"mfa:{uid}"})
    from services.account_erasure import erase_account_traces, schedule_late_sweep
    await erase_account_traces(uid, email)
    await db.users.delete_one({"user_id": uid})
    schedule_late_sweep(uid, email)
    auth_mod.clear_session_cookie(response, request)
    return {"deleted": True}



@router.post("/profile/digest-preview")
async def digest_preview(user: dict = Depends(current_user)):
    """Send the requesting user a sample digest email so they can see the format."""
    email = user.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="No email on file for this account.")
    from services.email import build_digest_html, send_email, unsub_headers
    items = await db.notifications.find(
        {"user_id": user["user_id"], "read": {"$ne": True}}, {"_id": 0, "title": 1, "body": 1}
    ).sort("created_at", -1).limit(15).to_list(15)
    if not items:
        items = [
            {"title": "Someone hearted your artwork!", "body": "A member hearted your latest artwork."},
            {"title": "You're on a 3-day streak!", "body": "Keep capturing to grow your garage."},
        ]
    cadence = (user.get("preferences") or {}).get("emailDigest")
    cadence = cadence if cadence in ("daily", "weekly") else "daily"
    html = build_digest_html(user.get("name") or "", cadence, items, email)
    ok = await send_email(
        email,
        "Your Art Garage digest (preview)",
        html,
        headers=unsub_headers(email),
    )
    return {"sent": bool(ok), "email": email}


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


@router.post("/profile/change-password")
async def change_password(req: ChangePasswordRequest, request: Request, response: Response, user: dict = Depends(current_user)):
    full = await db.users.find_one({"user_id": user["user_id"]}, {"password_hash": 1, "auth_provider": 1})
    if not full:
        raise HTTPException(status_code=404, detail="Account not found.")
    if full.get("auth_provider") != "email" or not full.get("password_hash"):
        raise HTTPException(status_code=400, detail="This account signs in with Google and has no password to change.")
    if not await auth_mod.verify_password(req.current_password, full["password_hash"]):
        raise HTTPException(status_code=400, detail="Your current password is incorrect.")
    if req.current_password == req.new_password:
        raise HTTPException(status_code=400, detail="Your new password must be different from your current one.")
    from core.passwords import enforce_password_strength
    enforce_password_strength(req.new_password, email=user.get("email"), display_name=user.get("name"))
    now = datetime.now(timezone.utc)
    new_hash = await auth_mod.hash_password(req.new_password)
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"password_hash": new_hash, "password_changed_at": now.isoformat()}},
    )
    # Rotate this device's session and revoke all others (OWASP): delete every
    # session then re-issue a fresh one for the current browser.
    await db.user_sessions.delete_many({"user_id": user["user_id"]})
    from core.security_log import log_security_event
    await log_security_event("password_changed", request, user_id=user["user_id"])
    token = await auth_mod.create_session(db, user["user_id"])
    auth_mod.set_session_cookie(response, token)
    auth_mod.set_csrf_cookie(response, auth_mod.new_csrf_token(), request)
    return {"ok": True}


@router.post("/profile/gemini-key")
async def save_gemini_key(req: GeminiKeyUpdate, user: dict = Depends(current_user)):
    """Save (or replace) the caller's personal Gemini API key, encrypted at
    rest. Never echoed back — see services.users.public_user's has_gemini_key
    boolean for what the client is told."""
    if byok is None:
        raise HTTPException(status_code=501, detail="This feature isn't available right now.")
    if user.get("is_guest"):
        raise HTTPException(status_code=400, detail="Guests can't save an API key.")
    api_key = req.api_key.strip()
    await validate_gemini_key(api_key)
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {
            "gemini_api_key_enc": byok.encrypt(api_key),
            "gemini_key_added_at": datetime.now(timezone.utc).isoformat(),
        }, "$unset": {"sprites_billing_off": "", "sprites_checked_at": ""}},
    )
    return {"ok": True}


@router.post("/profile/email-change/resend")
async def resend_email_change_route(user: dict = Depends(current_user)):
    from services.email_change import resend_email_change
    await resend_email_change(user)
    return {"ok": True}


@router.delete("/profile/email-change")
async def cancel_email_change_mine(user: dict = Depends(current_user)):
    from services.email_change import cancel_for_user
    await cancel_for_user(user["user_id"])
    return {"ok": True}


@router.post("/profile/gemini-key/sprites-recheck")
async def recheck_sprites(user: dict = Depends(current_user)):
    """User says they've turned on billing: clear the flag so the next scan tries a sprite again."""
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$unset": {"sprites_billing_off": "", "sprites_checked_at": ""}},
    )
    return {"ok": True}


@router.delete("/profile/gemini-key")
async def remove_gemini_key(user: dict = Depends(current_user)):
    if byok is None:
        raise HTTPException(status_code=501, detail="This feature isn't available right now.")
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$unset": {"gemini_api_key_enc": "", "gemini_key_added_at": "",
                    "sprites_billing_off": "", "sprites_checked_at": ""}},
    )
    return {"ok": True}


def _unsub_page(heading: str, msg: str, action_html: str) -> str:
    """Self-contained HTML for the unsubscribe confirmation / result page."""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{heading} — Art Garage</title></head>
<body style="margin:0;font-family:Nunito,Segoe UI,Arial,sans-serif;background:#f5f3ef;color:#2b2b2b;">
<div style="max-width:460px;margin:12vh auto;background:#fff;border:2px solid #e6e2da;border-radius:16px;overflow:hidden;text-align:center;">
  <div style="background:#ff7a45;padding:16px;"><span style="font-family:Fredoka,Arial,sans-serif;font-size:22px;font-weight:700;color:#fff;">Art Garage</span></div>
  <div style="padding:32px 28px;">
    <h1 style="font-family:Fredoka,Arial,sans-serif;font-size:24px;margin:0 0 10px;">{heading}</h1>
    <p style="font-size:15px;line-height:1.6;color:#555;margin:0 0 24px;">{msg}</p>
    {action_html}
  </div>
</div></body></html>"""


@router.get("/email/unsubscribe")
async def email_unsubscribe_page(token: str):
    """Login-free unsubscribe CONFIRMATION page. GET NEVER mutates — email
    scanners/link-prefetchers can safely open it. The button POSTs to confirm."""
    from fastapi.responses import HTMLResponse
    from services.email import verify_unsub_token
    from core.config import APP_URL
    import html as _html

    email = verify_unsub_token(token)
    if not email:
        action = f'<a href="{APP_URL}/settings" style="display:inline-block;background:#ff7a45;color:#fff;text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;padding:12px 24px;border-radius:10px;">Open Settings</a>'
        return HTMLResponse(
            _unsub_page("Link problem", "This unsubscribe link is invalid or has expired. You can manage email preferences in Settings.", action),
            status_code=400,
        )
    safe_token = _html.escape(token)
    action = (
        f'<form method="post" action="{APP_URL}/api/email/unsubscribe?token={safe_token}" style="margin:0;">'
        f'<button type="submit" style="display:inline-block;background:#ff7a45;color:#fff;border:0;cursor:pointer;font-family:Fredoka,Arial,sans-serif;font-size:15px;font-weight:700;padding:12px 24px;border-radius:10px;">Yes, unsubscribe</button>'
        f'</form>'
        f'<div style="margin-top:14px;"><a href="{APP_URL}/settings" style="color:#8a8a8a;font-size:13px;text-decoration:underline;">No thanks, keep them</a></div>'
    )
    return HTMLResponse(
        _unsub_page("Unsubscribe from email digests?", "Confirm below to stop receiving Art Garage email digests. You can turn them back on anytime in Settings.", action),
    )


@router.post("/email/unsubscribe")
async def email_unsubscribe_confirm(token: str):
    """Actual state change (RFC 8058 one-click + confirmation-form target).
    Login-free: authorised by the signed HMAC token in the URL, not a session."""
    from fastapi.responses import HTMLResponse
    from services.email import verify_unsub_token
    from core.config import APP_URL

    email = verify_unsub_token(token)
    ok = False
    if email:
        res = await db.users.update_one({"email": email}, {"$set": {"preferences.emailDigest": "off"}})
        ok = res.matched_count > 0
    if ok:
        heading, msg = "You're unsubscribed", "You'll no longer receive email digests. You can turn them back on anytime in Settings."
    else:
        heading, msg = "Link problem", "This unsubscribe link is invalid or has expired. You can manage email preferences in Settings."
    action = f'<a href="{APP_URL}/settings" style="display:inline-block;background:#ff7a45;color:#fff;text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;padding:12px 24px;border-radius:10px;">Open Settings</a>'
    return HTMLResponse(_unsub_page(heading, msg, action), status_code=200 if ok else 400)
