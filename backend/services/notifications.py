"""Server-side notification store: badge unlocks, quest completions, streak
milestones, and community spotlight entries — so users can review events they
missed as a toast."""
import uuid
from datetime import datetime, timezone

from core.db import db

from services.push import fire_push

STREAK_MILESTONES = (3, 7, 14, 30, 50, 100)

# Maps a notification `type` to the user preference key that gates it.
# Missing types are always allowed.
PREF_KEY = {
    "badge": "badges",
    "quest": "quests",
    "streak": "streaks",
    "streak_risk": "streaks",
    "spotlight": "spotlight",
    "trending": "spotlight",
    "reaction": "reactions",
    "comment": "comments",
    "leaderboard": "leaderboard",
    "digest": "digest",
    "follow": "follows",
    "app_update": "appUpdates",
}


async def _prefs(user_id):
    u = await db.users.find_one({"user_id": user_id}, {"_id": 0, "preferences": 1})
    return ((u or {}).get("preferences") or {}).get("notifPrefs") or {}


async def _allowed(user_id, notif_type):
    key = PREF_KEY.get(notif_type)
    if not key:
        return True
    prefs = await _prefs(user_id)
    return prefs.get(key, True)


async def notify(user_id, type, title, body, icon, link=None, dedupe_key=None, actor_id=None):
    """Insert a notification for a user, skipping if this dedupe_key has already
    been sent to the user, or if the user has muted this notification type.

    De-duplication is tracked in `notification_log`, which PERSISTS even after the
    user clears/deletes the notification. This is what stops cleared notifications
    from repopulating when a read/load path (e.g. the spotlight re-detector) calls
    notify() again with the same key. Date/week-scoped keys still re-notify in a
    new period because the key itself changes.
    """
    if not user_id:
        return
    if not await _allowed(user_id, type):
        return
    now_iso = datetime.now(timezone.utc).isoformat()
    if dedupe_key:
        seen = await db.notification_log.find_one(
            {"user_id": user_id, "dedupe_key": dedupe_key}, {"_id": 1}
        )
        if seen:
            return
        # Pre-existing notification created before the ledger existed: backfill the
        # ledger (so it won't repopulate once cleared) and skip re-creating it.
        existing = await db.notifications.find_one(
            {"user_id": user_id, "dedupe_key": dedupe_key}, {"_id": 1}
        )
        if existing:
            await db.notification_log.update_one(
                {"user_id": user_id, "dedupe_key": dedupe_key},
                {"$setOnInsert": {"user_id": user_id, "dedupe_key": dedupe_key, "first_sent_at": now_iso}},
                upsert=True,
            )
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
        "created_at": now_iso,
        **({"actor_id": actor_id} if actor_id else {}),
    })
    if dedupe_key:
        await db.notification_log.update_one(
            {"user_id": user_id, "dedupe_key": dedupe_key},
            {"$setOnInsert": {"user_id": user_id, "dedupe_key": dedupe_key, "first_sent_at": now_iso}},
            upsert=True,
        )
    fire_push(user_id, title, body, link, dedupe_key)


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


async def notify_streak_risk(user_id, date, at_risk, spotting=0, quest=0):
    """At most one per local day (dedupe key) covering every streak at risk."""
    parts = []
    if "spotting" in at_risk:
        parts.append(f"{spotting}-day spotting streak (collect a vehicle)")
    if "quest" in at_risk:
        parts.append(f"{quest}-day quest streak (finish both daily quests)")
    if parts:
        title = "Keep your streaks alive"
        body = f"At risk: your {' and your '.join(parts)} — keep {'them' if len(parts) > 1 else 'it'} going before the day ends."
    else:
        title, body = "Daily quests waiting", "You still have daily quests to complete before the day ends."
    await notify(user_id, "streak_risk", title, body, "AlarmClock", link="/scan",
                 dedupe_key=f"streak_risk:{date}")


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


async def notify_reaction(target_type, target_id, reactor_id):
    """Notify a vehicle/route owner that someone reacted, batched into a single
    rolling notification per item ('N people reacted to your X')."""
    coll = {"vehicle": db.car_records, "route": db.routes, "event": db.events}[target_type]
    doc = await coll.find_one(
        {"id": target_id}, {"_id": 0, "user_id": 1, "creator_id": 1, "make": 1, "model": 1, "name": 1, "title": 1}
    )
    if not doc:
        return
    owner_id = doc.get("creator_id") if target_type == "event" else doc.get("user_id")
    if not owner_id or owner_id == reactor_id:
        return
    owner = await db.users.find_one(
        {"user_id": owner_id}, {"_id": 0, "is_guest": 1, "preferences": 1}
    )
    if owner is None or owner.get("is_guest"):  # projection may return {} for real users
        return
    prefs = (owner.get("preferences") or {}).get("notifPrefs") or {}
    if not prefs.get("reactions", True):
        return
    reactors = await db.reactions.distinct(
        "user_id", {"target_type": target_type, "target_id": target_id}
    )
    others = [r for r in reactors if r and r != owner_id]
    total = len(others)
    if total == 0:
        return
    if target_type == "vehicle":
        label = (f"{doc.get('make', '')} {doc.get('model', '')}".strip()) or "ride"
        link = f"/garage?focus={target_id}"
    elif target_type == "event":
        label = doc.get("title") or "event"
        link = f"/events/{target_id}"
    else:
        label = doc.get("name") or "route"
        link = f"/routes/{target_id}"
    body = (
        f"Someone hearted your {label}."
        if total == 1
        else f"{total} people hearted your {label}."
    )
    dedupe = f"reaction:{target_type}:{target_id}"
    fields = {
        "type": "reaction", "title": "New heart!", "body": body,
        "icon": "Heart", "link": link, "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    existing = await db.notifications.find_one(
        {"user_id": owner_id, "dedupe_key": dedupe}, {"_id": 1}
    )
    if existing:
        await db.notifications.update_one({"_id": existing["_id"]}, {"$set": fields})
    else:
        await db.notifications.insert_one(
            {"id": str(uuid.uuid4()), "user_id": owner_id, "dedupe_key": dedupe, **fields}
        )
    fire_push(owner_id, fields["title"], fields["body"], fields["link"], dedupe)


async def notify_supporter_badge(user_id):
    await notify(
        user_id, "supporter", "You're a Supporter!",
        "Thank you for backing Art Garage! Your Supporter badge, gold ring and Golden Cruiser avatar are unlocked.",
        "Heart", link="/profile",
    )


async def notify_trending_route(user_id, route_name, route_id, dedupe_key=None):
    await notify(
        user_id, "trending",
        "Trending route!",
        f'Your route "{route_name}" is the community\'s trending route this week.',
        "Route",
        link=f"/routes/{route_id}",
        dedupe_key=dedupe_key,
    )


async def notify_rarest_find(user_id, vehicle_label, vehicle_id, dedupe_key=None):
    await notify(
        user_id, "spotlight",
        "New rarest find!",
        f"Your {vehicle_label} just landed in the community's Rarest Finds.",
        "Gem",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind=rarest",
        dedupe_key=dedupe_key,
    )


async def notify_most_loved_top(user_id, vehicle_label, vehicle_id, dedupe_key=None):
    await notify(
        user_id, "spotlight",
        "You're #1 in Most Loved!",
        f"Your {vehicle_label} is the community's most-loved ride right now.",
        "Trophy",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind=loved",
        dedupe_key=dedupe_key,
    )


async def notify_rarest_dropped(user_id, vehicle_label, vehicle_id, dedupe_key=None):
    await notify(
        user_id, "spotlight",
        "Slipped out of Rarest Finds",
        f"Your {vehicle_label} just dropped out of the community's Rarest Finds — scan a rarer ride to climb back up!",
        "Gem",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind=rarest",
        dedupe_key=dedupe_key,
    )


async def notify_most_loved_overtaken(user_id, vehicle_label, vehicle_id, dedupe_key=None):
    await notify(
        user_id, "spotlight",
        "You lost the Most Loved crown",
        f"Your {vehicle_label} is no longer #1 Most Loved — someone edged ahead. Time to win back the crown!",
        "Trophy",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind=loved",
        dedupe_key=dedupe_key,
    )


async def notify_most_loved_closecall(user_id, vehicle_label, vehicle_id, gap, dedupe_key=None):
    if gap <= 0:
        tail = "tied for the top spot — one more heart takes the crown"
    elif gap == 1:
        tail = "just one heart away from #1"
    else:
        tail = f"only {gap} hearts away from #1"
    await notify(
        user_id, "spotlight",
        "So close to #1!",
        f"Your {vehicle_label} is {tail} in Most Loved. A little push could put it on top!",
        "Heart",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind=loved",
        dedupe_key=dedupe_key,
    )


async def notify_most_loved_reclaimed(user_id, vehicle_label, vehicle_id, dedupe_key=None):
    await notify(
        user_id, "spotlight",
        "You reclaimed the Most Loved crown!",
        f"Your {vehicle_label} is back on top as the community's most-loved ride. Welcome back to #1!",
        "Crown",
        link=f"/feed?view=discover&focusTile={vehicle_id}&focusKind=loved",
        dedupe_key=dedupe_key,
    )


async def notify_scene_of_week(user_id, vehicle_label, vehicle_id, dedupe_key=None):
    await notify(
        user_id, "spotlight",
        "Scene of the Week winner!",
        f"Your {vehicle_label} scene is the community's Scene of the Week. Nice shot!",
        "Trophy",
        link=f"/feed?view=discover&focusScene={vehicle_id}",
        dedupe_key=dedupe_key,
    )


async def notify_leaderboard(user_id, rank, dedupe_key=None):
    await notify(
        user_id, "leaderboard",
        f"You're #{rank} on the leaderboard!",
        f"You're ranked #{rank} on the quest leaderboard this week. Keep it up!",
        "Milestone",
        link="/feed?view=discover&panel=leaderboards&lb=quests",
        dedupe_key=dedupe_key,
    )


async def notify_digest(user_id, stats, dedupe_key=None):
    parts = []
    if stats.get("rides"):
        parts.append(f"{stats['rides']} new ride{'s' if stats['rides'] != 1 else ''}")
    if stats.get("routes"):
        parts.append(f"{stats['routes']} route{'s' if stats['routes'] != 1 else ''}")
    if stats.get("km"):
        parts.append(f"{stats['km']} km on the road")
    if not parts:
        return
    body = "This week: " + ", ".join(parts) + ". Keep exploring!"
    await notify(
        user_id, "digest", "Your week in Art Garage", body, "Sparkles",
        link="/profile", dedupe_key=dedupe_key,
    )


async def notify_event_interest(event_id, actor_id):
    """Notify an event's creator that someone is interested, batched into a
    single rolling notification per event ('N people are interested in X')."""
    ev = await db.events.find_one(
        {"id": event_id}, {"_id": 0, "creator_id": 1, "title": 1}
    )
    if not ev:
        return
    owner_id = ev.get("creator_id")
    if not owner_id or owner_id == actor_id:
        return
    owner = await db.users.find_one(
        {"user_id": owner_id}, {"_id": 0, "is_guest": 1}
    )
    if owner is None or owner.get("is_guest"):  # projection may return {} for real users
        return
    interested = await db.event_interest.distinct("user_id", {"event_id": event_id})
    others = [u for u in interested if u and u != owner_id]
    total = len(others)
    if total == 0:
        return
    title_ev = ev.get("title") or "your event"
    body = (
        f"Someone's interested in \u201c{title_ev}\u201d."
        if total == 1
        else f"{total} people are interested in \u201c{title_ev}\u201d."
    )
    dedupe = f"event_interest:{event_id}"
    fields = {
        "type": "event", "title": "New interest in your event!", "body": body,
        "icon": "Calendar", "link": f"/events/{event_id}", "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    existing = await db.notifications.find_one(
        {"user_id": owner_id, "dedupe_key": dedupe}, {"_id": 1}
    )
    if existing:
        await db.notifications.update_one({"_id": existing["_id"]}, {"$set": fields})
    else:
        await db.notifications.insert_one(
            {"id": str(uuid.uuid4()), "user_id": owner_id, "dedupe_key": dedupe, **fields}
        )
    fire_push(owner_id, fields["title"], fields["body"], fields["link"], dedupe)


async def notify_event_photos(event_id, actor_id):
    """Tell the host attendees added photos, as one rolling notification per event."""
    ev = await db.events.find_one({"id": event_id}, {"_id": 0, "creator_id": 1, "title": 1})
    owner_id = (ev or {}).get("creator_id")
    if not owner_id or owner_id == actor_id:
        return
    owner = await db.users.find_one({"user_id": owner_id}, {"_id": 0, "is_guest": 1})
    if owner is None or owner.get("is_guest"):  # projection may return {} for real users
        return
    total = await db.event_photos.count_documents({"event_id": event_id, "user_id": {"$ne": owner_id}})
    if not total:
        return
    title_ev = ev.get("title") or "your event"
    body = (f"An attendee shared a photo from \u201c{title_ev}\u201d." if total == 1
            else f"Attendees have shared {total} photos from \u201c{title_ev}\u201d.")
    dedupe = f"event_photos:{event_id}"
    fields = {
        "type": "event", "title": "New photos from your meet!", "body": body,
        "icon": "Camera", "link": f"/events/{event_id}", "read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    existing = await db.notifications.find_one({"user_id": owner_id, "dedupe_key": dedupe}, {"_id": 1})
    if existing:
        await db.notifications.update_one({"_id": existing["_id"]}, {"$set": fields})
    else:
        await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": owner_id, "dedupe_key": dedupe, **fields})
    fire_push(owner_id, fields["title"], fields["body"], fields["link"], dedupe)


async def _rolling(user_id, dedupe, fields):
    """Insert or refresh one rolling notification (e.g. per-item comment roll-up)."""
    fields = {**fields, "read": False, "created_at": datetime.now(timezone.utc).isoformat()}
    existing = await db.notifications.find_one({"user_id": user_id, "dedupe_key": dedupe}, {"_id": 1})
    if existing:
        await db.notifications.update_one({"_id": existing["_id"]}, {"$set": fields})
    else:
        await db.notifications.insert_one({"id": str(uuid.uuid4()), "user_id": user_id, "dedupe_key": dedupe, **fields})
    fire_push(user_id, fields["title"], fields["body"], fields.get("link"), dedupe)


async def notify_comment(target_type, target_id, target, actor_id, actor_name, text):
    """Tell the item's owner about new comments — one rolling alert per item."""
    owner_id = target.get("owner_id")
    if not owner_id or owner_id == actor_id or not await _allowed(owner_id, "comment"):
        return
    if await db.user_blocks.find_one({"blocker_id": owner_id, "blocked_id": actor_id}, {"_id": 1}):
        return
    since = (await db.notifications.find_one(
        {"user_id": owner_id, "dedupe_key": f"comments:{target_type}:{target_id}", "read": False},
        {"_id": 0, "since": 1}) or {}).get("since") or datetime.now(timezone.utc).isoformat()
    n = await db.comments.count_documents({"target_type": target_type, "target_id": target_id,
                                           "user_id": {"$ne": owner_id}, "status": {"$ne": "removed"},
                                           "created_at": {"$gte": since}})
    label = target.get("label") or "your post"
    snippet = text if len(text) <= 80 else text[:77] + "\u2026"
    body = (f"{actor_name}: \u201c{snippet}\u201d" if n <= 1 else f"{n} new comments on {label}.")
    await _rolling(owner_id, f"comments:{target_type}:{target_id}", {
        "type": "comment", "title": f"New comment on {label}" if n <= 1 else "New comments", "body": body,
        "icon": "MessageCircle", "link": target.get("link"), "since": since, "actor_id": actor_id,
    })


async def notify_mentions(user_ids, comment_id, target, actor_id, actor_name):
    for uid in user_ids:
        if uid == actor_id:
            continue
        if await db.user_blocks.find_one({"blocker_id": uid, "blocked_id": actor_id}, {"_id": 1}):
            continue
        await notify(uid, "comment", f"{actor_name} mentioned you",
                     f"In a comment on {target.get('label', 'a post').replace('your ', '')}.", "AtSign",
                     link=target.get("link"), dedupe_key=f"mention:{comment_id}:{uid}", actor_id=actor_id)


async def notify_host_update(event, comment_id, text):
    """Pinned host update → every member marked Interested (except the host)."""
    snippet = text if len(text) <= 100 else text[:97] + "\u2026"
    async for row in db.event_interest.find({"event_id": event["id"]}, {"_id": 0, "user_id": 1}):
        uid = row.get("user_id")
        if uid and uid != event.get("creator_id"):
            await notify(uid, "event", f"Host update: {event.get('title') or 'an event'}", snippet, "Megaphone",
                         link=f"/events/{event['id']}", dedupe_key=f"host_update:{comment_id}:{uid}",
                         actor_id=event.get("creator_id"))


async def notify_event_recap(event):
    """Host published a recap → members marked Interested (except the host), once per event."""
    async for row in db.event_interest.find({"event_id": event["id"]}, {"_id": 0, "user_id": 1}):
        uid = row.get("user_id")
        if uid and uid != event.get("creator_id"):
            await notify(uid, "event", f"Recap: {event.get('title') or 'an event'}", "The host shared a recap of the event.",
                         "Camera", link=f"/events/{event['id']}", dedupe_key=f"event_recap:{event['id']}:{uid}",
                         actor_id=event.get("creator_id"))


async def notify_event_reminder(user_id, event_id, title, dedupe_key=None):
    await notify(
        user_id, "event", "Event coming up! \U0001F5D3\uFE0F",
        f"\u201c{title}\u201d is happening within 24 hours. See you there!",
        "Calendar", link=f"/events/{event_id}", dedupe_key=dedupe_key,
    )


async def notify_event_starting(user_id, event_id, title, dedupe_key=None):
    await notify(
        user_id, "event", "Starting soon \u2014 check in! \U0001F4CD",
        f"\u201c{title}\u201d starts in about 15 minutes. Tap \u201cI\u2019m here\u201d when you arrive!",
        "MapPinCheck", link=f"/events/{event_id}", dedupe_key=dedupe_key,
    )


async def notify_follow(user_id, follower_id):
    f = await db.users.find_one({"user_id": follower_id}, {"_id": 0, "name": 1})
    name = (f or {}).get("name") or "Someone"
    await notify(
        user_id, "follow", "New follower!",
        f"{name} started following you.",
        "UserPlus", link=f"/u/{follower_id}",
    )


async def notify_level_up(user_id, level, title):
    await notify(
        user_id, "level", f"Level {level} reached! \U0001F389",
        f"You're now a {title}. Keep scanning, driving and collecting to level up!",
        "TrendingUp", link="/profile", dedupe_key=f"level:{level}",
    )
