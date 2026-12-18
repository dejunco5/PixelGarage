"""Shared badge recomputation over a user's collected records and routes."""
import logging
from datetime import datetime, timezone

from core.db import db
from badges import BADGES, STYLE_BADGE_IDS, evaluate_badges, with_style_golds
from services.notifications import notify_badges, notify_level_up
from services.rarity import rarity_from_record

# Rarity badges moved from community-count to AI real-world scoring; keep any a
# member already earned so the data-source change never revokes an achievement.
_STICKY_RARITY_BADGES = {"rarity_legendary_1", "rarity_legendary_3", "rarity_epic_5", "rarity_only_one", "rarity_mythic_3", "types_all",
                         "toy_rarity_epic_1", "toy_rarity_legendary_1"}
from services.leveling import compute_xp, level_from_xp, title_for, TIER_XP

logger = logging.getLogger(__name__)

_TIER_BY_BADGE = {b["id"]: b.get("tier") for b in BADGES}

_REC_FIELDS = {
    "_id": 0, "make": 1, "model": 1, "vehicle_type": 1, "is_toy": 1, "is_fictional": 1, "year_range": 1,
    "color": 1, "livery": 1, "traits": 1, "owned": 1, "lat": 1, "lng": 1, "created_at": 1,
    "art_style": 1, "sprite_status": 1, "sprite_image": 1, "rarity_score": 1, "rarity_reason": 1,
}
_ROUTE_FIELDS = {
    "_id": 0, "distance_km": 1, "source": 1, "vehicle": 1, "weather": 1,
}


async def apply_badges(user: dict, trigger: dict = None):
    """Recompute badges + XP for a user, persist, and return
    (earned_set, new_badges, level_up). level_up is None or {level, title}.
    trigger (optional) is a small {kind,id,label,image} descriptor of the item
    that drove this action (vehicle/route/event); any badge newly earned here is
    attributed to it for the badge detail card's 'Unlocked by' indicator."""
    user_id = user["user_id"]
    fresh = await db.users.find_one(
        {"user_id": user_id},
        {"_id": 0, "earned_badges": 1, "badge_earned_at": 1, "badge_source": 1, "total_quests_completed": 1, "xp": 1, "secret_progress": 1, "hunts_completed": 1, "spotlight_hits": 1, "quest_streak_best": 1, "rare_quests_completed": 1, "timezone": 1, "technical_looks_used": 1, "art_looks_used": 1, "challenge_weeks": 1, "landmark_approvals": 1, "landmark_stamps": 1, "is_guest": 1},
    ) or {}
    records = await db.car_records.find(
        {"user_id": user_id, "collected": {"$ne": False}}, _REC_FIELDS
    ).to_list(20000)
    routes = await db.routes.find({"user_id": user_id}, _ROUTE_FIELDS).to_list(20000)

    events_created = await db.events.count_documents(
        {"creator_id": user_id, "status": {"$ne": "hidden"}}
    )
    checkins = await db.event_checkins.count_documents({"user_id": user_id})
    photo_meets = len(await db.event_photos.distinct("event_id", {"user_id": user_id}))
    from services.comments import badge_metrics
    n_comments, comment_hearts = await badge_metrics(user_id)

    rarities = await _record_rarities(records)
    quests_completed = int(fresh.get("total_quests_completed") or 0)
    hunts_completed = int(fresh.get("hunts_completed") or 0)
    spotlight_hits = int(fresh.get("spotlight_hits") or 0)
    quest_streak_best = int(fresh.get("quest_streak_best") or 0)
    rare_quests_completed = int(fresh.get("rare_quests_completed") or 0)
    from services.challenge import note_challenge_week
    this_week = await note_challenge_week({**fresh, "user_id": user_id})
    challenge_weeks = len(set(fresh.get("challenge_weeks") or []) | ({this_week} if this_week else set()))

    earned = evaluate_badges(
        records, routes, quests_completed, events_created, checkins, rarities,
        secret_progress=fresh.get("secret_progress"), hunts_completed=hunts_completed,
        spotlight_hits=spotlight_hits, quest_streak_best=quest_streak_best,
        tz=fresh.get("timezone"), looks_used=looks_ever_used(fresh),
        photo_meets=photo_meets, comments=n_comments, comment_hearts=comment_hearts,
    )
    previous = set(fresh.get("earned_badges", []))
    # Rarity badges switched from community-count to AI real-world scoring. A
    # member's older vehicles aren't AI-rated yet (unrated until re-scanned), so
    # don't revoke rarity achievements they already earned — keep them sticky.
    earned |= (previous & _STICKY_RARITY_BADGES)
    # Art-style badges are never revoked, and group golds follow already-earned per-look badges.
    earned = with_style_golds(earned | (previous & STYLE_BADGE_IDS))
    # Phase 27: landmark badges from the member's stamps; sticky like style badges (never revoked).
    from badges import landmark_badges, LANDMARK_BADGE_IDS
    stamps = await db.landmark_checkins.find({"user_id": user_id}, {"_id": 0, "landmark_id": 1, "category": 1, "country": 1,
                                                                    "continent": 1}).to_list(20000)
    hidden = await db.landmarks.distinct("id", {"hidden": True})  # Phase 28: hidden ones leave collection targets
    earned |= landmark_badges(stamps, hidden) | (previous & LANDMARK_BADGE_IDS)
    new_ids = earned - previous

    badge_xp = sum(TIER_XP.get(_TIER_BY_BADGE.get(bid), 40) for bid in earned)
    xp = compute_xp(records, routes, quests_completed, events_created, checkins, rarities, badge_xp, hunts_completed, spotlight_hits, rare_quests_completed, challenge_weeks,
                    len(set(fresh.get("landmark_approvals") or [])), len(set(fresh.get("landmark_stamps") or [])))
    had_xp = fresh.get("xp") is not None
    old_level = level_from_xp(fresh.get("xp") or 0)
    new_level = level_from_xp(xp)

    updates = {}
    if earned != previous:
        updates["earned_badges"] = sorted(earned)
    if new_ids:
        # Stamp the unlock time for each newly earned badge (kept forever so the
        # badge detail card can show "unlocked on ..."). Existing stamps are left
        # untouched; badges earned before this feature simply have none.
        meta = dict(fresh.get("badge_earned_at") or {})
        now_iso = datetime.now(timezone.utc).isoformat()
        for bid in new_ids:
            meta.setdefault(bid, now_iso)
        updates["badge_earned_at"] = meta
        if trigger:
            # Attribute each newly earned badge to the item that drove this action
            # (the "Unlocked by" chip). setdefault => never overwrite an existing one.
            src = dict(fresh.get("badge_source") or {})
            for bid in new_ids:
                src.setdefault(bid, trigger)
            updates["badge_source"] = src
    if xp != (fresh.get("xp") or 0) or not had_xp:
        updates["xp"] = xp
        updates["level"] = new_level
    if updates:
        await db.users.update_one({"user_id": user_id}, {"$set": updates})

    new_badges = [b for b in BADGES if b["id"] in new_ids]
    if new_badges:
        await notify_badges(user_id, new_badges)

    level_up = None
    if had_xp and new_level > old_level:
        level_up = {"level": new_level, "title": title_for(new_level)}
        await notify_level_up(user_id, new_level, title_for(new_level))

    return earned, new_badges, level_up


async def remove_retired_badge(bid="spotlight_spotter"):
    """Owner, 2026-12: retire a badge entirely. Pull it from holders, drop its unlock notifications, then recompute
    XP/level through apply_badges (its badge XP goes; level-downs are silent). Idempotent: a re-run finds no holders."""
    holders = await db.users.find({"earned_badges": bid}, {"_id": 0, "user_id": 1, "xp": 1}).to_list(None)
    report = []
    for h in holders:
        await db.users.update_one({"user_id": h["user_id"]}, {"$pull": {"earned_badges": bid},
                                                              "$unset": {f"badge_earned_at.{bid}": "", f"badge_source.{bid}": ""}})
        await apply_badges({"user_id": h["user_id"]})
        after = await db.users.find_one({"user_id": h["user_id"]}, {"_id": 0, "xp": 1})
        report.append({"user_id": h["user_id"], "xp_before": h.get("xp") or 0, "xp_after": after.get("xp") or 0,
                       "level_before": level_from_xp(h.get("xp") or 0), "level_after": level_from_xp(after.get("xp") or 0)})
    gone = await db.notifications.delete_many({"type": "badge", "$or": [{"dedupe_key": f"badge:{bid}"}, {"link": f"/profile?badge={bid}"}]})
    summary = {"badge": bid, "holders": len(report), "notifications_removed": gone.deleted_count,
               "level_changes": sum(1 for r in report if r["level_after"] != r["level_before"]), "members": report}
    if report or gone.deleted_count:
        await db.app_meta.update_one({"_id": f"retired_badge:{bid}"}, {"$set": summary}, upsert=True)
    logger.info("retired badge %s: %s holders, %s notifications, %s level changes", bid, summary["holders"],
                gone.deleted_count, summary["level_changes"])
    return summary


def vehicle_trigger(doc):
    """{kind,id,label,image} for a scanned/collected vehicle record."""
    parts = [doc.get("year"), doc.get("make"), doc.get("model")]
    label = " ".join(
        str(x) for x in parts if x and str(x).lower() not in ("unknown", "none")
    ).strip()
    return {
        "kind": "vehicle", "id": doc.get("id"),
        "label": label or (doc.get("make") or "Vehicle"),
        "image": doc.get("sprite_image") or doc.get("original_image"),
    }


def route_trigger(doc):
    return {"kind": "route", "id": doc.get("id"), "label": doc.get("name") or "Route", "image": None}


def event_trigger(doc):
    return {"kind": "event", "id": doc.get("id"), "label": doc.get("title") or "Event", "image": doc.get("cover_image")}


async def _record_rarities(records):
    """Each record's AI real-world rarity (stored at recognition). None if unrated."""
    return [rarity_from_record(r) for r in records]


def looks_ever_used(user):
    """Every look a member has ever rendered: the history fields plus looks behind earned per-look badges."""
    from services.styles import STYLES
    earned = {b[len("style_"):] for b in (user.get("earned_badges") or []) if b.startswith("style_")}
    return set(user.get("art_looks_used") or []) | set(user.get("technical_looks_used") or []) | (earned & set(STYLES))


async def note_art_look(user_id, style):
    """Remember each look a member has rendered (re-renders replace art, the badges shouldn't forget)."""
    from services.styles import STYLES, TECHNICAL_IDS
    if style not in STYLES:
        return
    add = {"art_looks_used": style}
    if style in TECHNICAL_IDS:
        add["technical_looks_used"] = style  # legacy field, still written
    await db.users.update_one({"user_id": user_id}, {"$addToSet": add})
    # Every finished render (re-renders too) is logged for the style-week challenge count.
    u = await db.users.find_one({"user_id": user_id}, {"_id": 0, "is_guest": 1, "preferences.profileVisibility": 1}) or {}
    if not u.get("is_guest"):
        now = datetime.now(timezone.utc)
        await db.art_renders.insert_one({
            "user_id": user_id, "style": style, "at": now.isoformat(), "created": now,
            "owner_private": (u.get("preferences") or {}).get("profileVisibility") == "private",
        })


async def award_style_golds(user):
    """Persist group golds implied by per-look badges already earned (retroactive) and send the normal
    badge-unlock notification (deduped per member per badge); returns the earned set."""
    earned = set(user.get("earned_badges") or [])
    new = with_style_golds(earned) - earned
    if new:
        now_iso = datetime.now(timezone.utc).isoformat()
        await db.users.update_one(
            {"user_id": user["user_id"]},
            {"$addToSet": {"earned_badges": {"$each": sorted(new)}},
             "$set": {f"badge_earned_at.{b}": now_iso for b in new}},
        )
        await _notify_golds(user["user_id"], new)
    return earned | new


async def _notify_golds(user_id, gold_ids):
    from services.notifications import notify_badges
    await notify_badges(user_id, [b for b in BADGES if b["id"] in gold_ids])


async def backfill_style_golds():
    """One-time (Phase 22): award group golds to members who already hold every per-look badge in a group."""
    async for u in db.users.find({"earned_badges": {"$regex": "^style_"}}, {"_id": 0, "user_id": 1, "earned_badges": 1}):
        await award_style_golds(u)


async def notify_silent_style_golds():
    """One-time catch-up: the first backfill awarded new group golds silently; send each one its unlock
    notification. The badge:<id> dedupe key (shared with the normal award path) makes it exactly once."""
    from badges import STYLE_GROUP_GOLDS
    golds = sorted(set(STYLE_GROUP_GOLDS) - {"style_technical"})
    async for u in db.users.find({"earned_badges": {"$in": golds}}, {"_id": 0, "user_id": 1, "earned_badges": 1}):
        await _notify_golds(u["user_id"], set(u["earned_badges"]) & set(golds))
