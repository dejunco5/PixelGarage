"""Phase 23: gold-group badge progress, style weeks in the Weekly Challenge, standard challenge XP
(REQ-269–278). Isolated DB, no AI calls (renders are logged through note_art_look directly)."""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import run_app_coro  # noqa: E402

from services import challenge as chmod  # noqa: E402
from services.challenge import CHALLENGES, STYLE_ROTATION, active_challenge, featured_look, week_key  # noqa: E402
from services.styles import STYLES  # noqa: E402

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
RELEASE = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)  # 2026-W51


def _weeks(n, start=RELEASE):
    return [start + timedelta(weeks=i) for i in range(n)]


# ---------- rotation ----------

def test_81_week_rotation():
    weeks = _weeks(81)
    kinds = [active_challenge(d)["kind"] == "style" for d in weeks]
    assert kinds == [i % 3 == 1 for i in range(81)], "every 3rd week (2026-W52 first) is a style week"
    looks = [featured_look(d) for d in weeks if featured_look(d)]
    assert len(looks) == 27 and len(set(looks)) == 27, "27 style weeks: no look repeats"
    assert "custom" not in looks and "custom" not in STYLE_ROTATION
    assert sorted(STYLE_ROTATION) == sorted(s for s in STYLES if s != "custom")
    # A full cycle features every non-Custom look once before any repeats, then the same order again.
    cycle = len(STYLE_ROTATION)
    longer = [featured_look(d) for d in _weeks(3 * cycle * 2) if featured_look(d)]
    assert longer[:cycle] == STYLE_ROTATION and longer[cycle:2 * cycle] == STYLE_ROTATION
    assert featured_look(RELEASE) is None and featured_look(RELEASE + timedelta(weeks=1)) == "pixel_art"


def test_goal_weeks_keep_existing_order():
    goals = [active_challenge(d)["id"] for d in _weeks(135) if active_challenge(d)["kind"] != "style"]
    ids = [c["id"] for c in CHALLENGES]
    assert len(ids) == 32  # Phase 27 added two landmark goals (test_phase27_rewards checks their placement)
    assert goals[0] == "live_direct", "the goal live at release is unchanged"
    start = ids.index(goals[0])
    assert goals == [ids[(start + i) % 32] for i in range(len(goals))], "existing order, none skipped"
    # ISO-53-week years don't break the sequence (2026 has W53).
    assert week_key(datetime(2026, 12, 31, tzinfo=timezone.utc)) == "2026-W53"


def test_style_week_copy():
    ch = chmod._style_challenge("claymation")
    assert ch["title"] == "Claymation Week"
    assert ch["desc"] == "Render artworks in Claymation across the community this week."
    assert ch["target"] == 20 and ch["unit"] == "artworks" and ch["icon"] == "Paintbrush"


def test_no_notification_on_style_week_start():
    src = open(chmod.__file__).read()
    assert "notify" not in src, "style weeks never notify"


# ---------- DB fixtures ----------

@pytest.fixture()
def seeded():
    ids = []

    def make(private=False):
        uid = f"TEST_p23_{uuid.uuid4().hex[:10]}"
        ids.append(uid)

        async def _ins():
            c = AsyncIOMotorClient(MONGO_URL)
            await c[DB_NAME].users.insert_one({
                "user_id": uid, "email": f"{uid.lower()}@example.com", "name": "TEST P23",
                "preferences": {"profileVisibility": "private"} if private else {}})
            c.close()
        asyncio.run(_ins())
        return uid

    yield make

    async def _clean():
        c = AsyncIOMotorClient(MONGO_URL)
        d = c[DB_NAME]
        for col in ("users", "notifications", "notification_log", "art_renders", "car_records"):
            await d[col].delete_many({"user_id": {"$in": ids}})
        c.close()
    asyncio.run(_clean())


def _db(fn):
    async def _go():
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            return await fn(c[DB_NAME])
        finally:
            c.close()
    return asyncio.run(_go())


def _user(uid):
    return _db(lambda d: d.users.find_one({"user_id": uid}, {"_id": 0}))


@pytest.fixture()
def clay_week(monkeypatch):
    ch = chmod._style_challenge("claymation")
    monkeypatch.setattr(chmod, "active_challenge", lambda dt=None: ch)
    return ch


def _render(uid, style, times=1):
    from services.gamification import note_art_look

    async def _go():
        for _ in range(times):
            await note_art_look(uid, style)
    run_app_coro(_go)


# ---------- style counting ----------

def test_style_week_counts_every_render_this_week(seeded, clay_week):
    a, b, p = seeded(), seeded(), seeded(private=True)
    _render(a, "claymation", times=2)  # a re-render is a new artwork in the look
    _render(b, "claymation")
    _render(b, "brick_build")  # another look: not counted
    _render(p, "claymation")  # private member: counted, never named
    last_week = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
    _db(lambda d: d.art_renders.insert_one({"user_id": a, "style": "claymation", "at": last_week}))
    out = run_app_coro(lambda: chmod.challenge_progress({"user_id": a}))
    assert out["kind"] == "style" and out["style"] == "claymation" and out["title"] == "Claymation Week"
    assert out["total"] >= 4 and out["me"] == 2
    assert out["xp_reward"] == 50
    names = {c["user_id"] for c in out["contributors"]}
    assert a in names and b in names and p not in names


# ---------- challenge XP ----------

def test_compute_xp_adds_50_per_week():
    from services.leveling import compute_xp
    base = compute_xp([], [], 0, 0, 0, [])
    assert compute_xp([], [], 0, 0, 0, [], challenge_weeks=1) - base == 50
    assert compute_xp([], [], 0, 0, 0, [], challenge_weeks=3) - base == 150


def test_xp_once_per_week_survives_recompute_and_deletion(seeded, clay_week):
    from services.gamification import apply_badges
    uid = seeded()
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    assert not _user(uid).get("challenge_weeks"), "no contribution yet"
    _render(uid, "claymation")
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    xp1 = _user(uid)["xp"]
    _render(uid, "claymation")  # second contribution, same week
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    u = _user(uid)
    assert u["challenge_weeks"] == [week_key()]
    assert u["xp"] == xp1, "no further XP for a repeat contribution"
    # The member's renders vanish (deleted artwork / expired log): the week and its XP stay.
    _db(lambda d: d.art_renders.delete_many({"user_id": uid}))
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    u = _user(uid)
    assert u["challenge_weeks"] == [week_key()] and u["xp"] == xp1


def test_next_week_awards_again_without_back_pay(seeded, clay_week):
    from services.challenge import note_challenge_week
    from services.gamification import apply_badges
    uid = seeded()
    # Renders from before release (earlier weeks) never back-pay.
    old = (datetime.now(timezone.utc) - timedelta(days=21)).isoformat()
    _db(lambda d: d.art_renders.insert_one({"user_id": uid, "style": "claymation", "at": old}))
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    assert not _user(uid).get("challenge_weeks")
    _render(uid, "claymation")
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    xp_week1 = _user(uid)["xp"]
    nxt = datetime.now(timezone.utc) + timedelta(weeks=1)
    _db(lambda d: d.art_renders.insert_one({"user_id": uid, "style": "claymation", "at": nxt.isoformat()}))
    run_app_coro(lambda: note_challenge_week({"user_id": uid}, dt=nxt))
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    u = _user(uid)
    assert u["challenge_weeks"] == [week_key(), week_key(nxt)]
    assert u["xp"] == xp_week1 + 50
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    assert _user(uid)["xp"] == xp_week1 + 50, "recompute never re-awards"


def test_scan_week_contribution_counts_too(seeded, monkeypatch):
    from services.challenge import note_challenge_week
    ch = next(c for c in CHALLENGES if c["id"] == "two_wheels")
    monkeypatch.setattr(chmod, "active_challenge", lambda dt=None: ch)
    uid = seeded()
    now = datetime.now(timezone.utc).isoformat()
    assert run_app_coro(lambda: note_challenge_week({"user_id": uid})) is None
    _db(lambda d: d.car_records.insert_one({"id": f"TEST_{uid}", "user_id": uid, "vehicle_type": "Motorcycle",
                                            "make": "Ducati", "model": "Monster", "created_at": now}))
    assert run_app_coro(lambda: note_challenge_week({"user_id": uid})) == week_key()


def test_guests_never_earn_challenge_xp(seeded, clay_week):
    from services.challenge import note_challenge_week
    assert run_app_coro(lambda: note_challenge_week({"user_id": "TEST_guest", "is_guest": True})) is None


# ---------- picker tag hook ----------

def test_featured_look_on_and_off():
    style_week = RELEASE + timedelta(weeks=1)
    assert featured_look(style_week) == "pixel_art"
    assert featured_look(RELEASE) is None and featured_look(RELEASE + timedelta(weeks=2)) is None


# ---------- gold group progress ----------

def test_gold_group_badge_progress():
    from badges import badge_progress, STYLE_GROUP_GOLDS
    recs = [{"art_style": s, "sprite_status": "ok", "make": "Mini", "model": s} for s in ("claymation", "brick_build")]
    prog = badge_progress(recs, [], 0, 0, 0, [], looks_used=["xray_view", "blueprint"])
    assert prog["style_toys_models"] == {"current": 2, "target": 3}
    assert prog["style_technical"] == {"current": 2, "target": 5}
    assert prog["style_carved_etched"] == {"current": 0, "target": 3}
    assert set(STYLE_GROUP_GOLDS) <= set(prog), "every gold group badge has a progress bar"
    full = badge_progress([], [], 0, 0, 0, [], looks_used=["wood_burn", "scrimshaw", "stone_relief"])
    assert full["style_carved_etched"] == {"current": 3, "target": 3}
