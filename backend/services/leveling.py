"""Driver XP + Level progression. Deterministic: XP is derived from a user's
stored state (collected vehicles, makes, rarity, routes, quests, events, badges)
so it's idempotent and abuse-proof — matching the badge recompute pattern."""

TIER_XP = {"bronze": 40, "silver": 70, "gold": 110, "platinum": 130, "diamond": 160}
RARITY_XP = {"rare": 10, "epic": 25, "legendary": 50, "mythic": 75}

# (min_level, title) — highest matching wins.
TITLES = ((30, "Legend"), (20, "Ace"), (15, "Veteran"), (10, "Collector"), (5, "Enthusiast"), (1, "Rookie"))


def level_from_xp(xp):
    xp = max(0, int(xp or 0))
    return max(1, int((xp / 50) ** 0.5))


def _floor_xp(level):
    """Total XP at the start of a level (level 1 starts at 0)."""
    return 50 * level * level if level >= 2 else 0


def title_for(level):
    for thr, name in TITLES:
        if level >= thr:
            return name
    return "Rookie"


def _next_title(level):
    for thr in sorted(thr for thr, _ in TITLES):
        if thr > level:
            return {"level": thr, "title": title_for(thr)}
    return None


def level_info(xp):
    xp = max(0, int(xp or 0))
    level = level_from_xp(xp)
    cur_floor = _floor_xp(level)
    next_floor = _floor_xp(level + 1)
    span = max(1, next_floor - cur_floor)
    into = xp - cur_floor
    return {
        "xp": xp,
        "level": level,
        "title": title_for(level),
        "xp_into_level": into,
        "xp_for_next": span,
        "xp_to_next": max(0, next_floor - xp),
        "percent": min(100, round(into / span * 100)),
        "next_title": _next_title(level),
    }


CHALLENGE_XP = 50  # weekly challenge: per member, per ISO week they contribute


LANDMARK_SUGGESTION_XP = 50  # Phase 26: once per approved suggested landmark
STAMP_XP = 25  # Phase 27: once per landmark stamp (durable users.landmark_stamps)


def compute_xp(records, routes, quests_completed, events_created, checkins, rarities, badge_xp=0, hunts_completed=0, spotlight_hits=0, rare_quests_completed=0, challenge_weeks=0, landmark_approvals=0, landmark_stamps=0):
    xp = 0
    xp += 20 * len(records)
    makes = {
        (r.get("make") or "").strip().lower() for r in records
        if (r.get("make") or "").strip()
        and not (r.get("is_toy") or r.get("is_fictional"))
    }
    xp += 15 * len(makes)
    for rr in (rarities or []):
        bonus = RARITY_XP.get((rr or {}).get("tier"), 0)
        xp += bonus // 2 if (rr or {}).get("kind") == "toy" else bonus  # toys earn half
    for rt in (routes or []):
        d = rt.get("distance_km") or 0
        xp += 15 + min(30, int(d))
    xp += 25 * int(quests_completed or 0)
    xp += 15 * int(rare_quests_completed or 0)
    xp += 30 * int(events_created or 0)
    xp += 15 * int(checkins or 0)
    xp += 75 * int(hunts_completed or 0)
    xp += 30 * int(spotlight_hits or 0)
    xp += int(badge_xp or 0)
    xp += CHALLENGE_XP * int(challenge_weeks or 0)  # one award per week contributed
    xp += LANDMARK_SUGGESTION_XP * int(landmark_approvals or 0)
    xp += STAMP_XP * int(landmark_stamps or 0)
    return int(xp)
