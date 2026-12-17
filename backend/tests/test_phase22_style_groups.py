"""Phase 22: 14 new looks + 9 data-driven style groups (REQ-251–268). Pure-python + isolated-DB checks;
no Gemini or moderation calls (prompts are built, never sent)."""
import asyncio
import os
import sys
import uuid

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import run_app_coro  # noqa: E402

from services.styles import STYLES, STYLE_GROUPS, TECHNICAL_IDS, expand_style_filter, group_of  # noqa: E402

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
NEW_LOOKS = {
    "travel_poster": "Grand Tourer", "graffiti": "Street Artist", "sunday_funnies": "Funny Pages",
    "tattoo_flash": "Flash Sheet", "woodcut_print": "Block Printer", "vintage_brochure": "Showroom Classic",
    "stained_glass": "Glass Act", "embroidered_patch": "Club Patch", "claymation": "Clay Modeller",
    "brick_build": "Brick by Brick", "diecast_toy": "Scale Model", "wood_burn": "Pyrographer",
    "scrimshaw": "Old Salt", "stone_relief": "Set in Stone",
}
OLD_IDS = {"pixel_art", "watercolour", "comic_ink", "oil_painting", "synthwave", "pencil_sketch", "papercraft",
           "low_poly", "pop_art", "custom", "blueprint", "technical_cutaway", "exploded_view", "xray_view",
           "patent_drawing"}
GOLDS = {"digital": "Digital Native", "painted": "Master Painter", "drawn_inked": "Ink Master",
         "print": "Printmaker", "crafted": "Maker's Mark", "toys_models": "Toy Box",
         "carved_etched": "Master Carver", "technical": "Technical Virtuoso"}
CAR = {"year": "2019", "color": "Red", "make": "Porsche", "model": "911", "vehicle_type": "Car"}


def _prompt(style, **kw):
    from services.ai import build_sprite_prompt
    return " ".join(x for x in build_sprite_prompt(CAR, style=style, **kw) if isinstance(x, str))


# ---------- group table ----------

def test_group_table_order_and_membership():
    assert [g["label"] for g in STYLE_GROUPS] == [
        "Digital", "Painted", "Drawn & Inked", "Print", "Crafted", "Toys & Models", "Carved & Etched",
        "Technical", "Custom"]
    looks = [sid for g in STYLE_GROUPS for sid in g["looks"]]
    assert sorted(looks) == sorted(STYLES), "every look sits in exactly one group"
    assert len(looks) == len(set(looks))
    assert OLD_IDS | set(NEW_LOOKS) == set(STYLES), "all existing ids still accepted"
    assert TECHNICAL_IDS == ("blueprint", "technical_cutaway", "exploded_view", "xray_view", "patent_drawing")
    assert group_of("graffiti") == "painted" and group_of("pixel_art") == "digital" and group_of("custom") == "custom"


def test_frontend_group_table_mirrors_backend():
    src = open(os.path.join(os.path.dirname(__file__), "../../frontend/src/components/StylePicker.jsx")).read()
    for g in STYLE_GROUPS:
        looks = ", ".join(f'"{x}"' for x in g["looks"])
        assert f'{{ id: "{g["id"]}", label: "{g["label"]}", looks: [{looks}] }}' in src, g["id"]


# ---------- filters ----------

def test_group_filter_expands_to_its_looks():
    from core.filters import apply_vehicle_filters
    q = {}
    apply_vehicle_filters(q, [], style="print")
    assert q["art_style"] == {"$in": ["pop_art", "woodcut_print", "vintage_brochure"]}
    q = {}
    apply_vehicle_filters(q, [], style="technical,brick_build")
    assert q["art_style"]["$in"] == [*TECHNICAL_IDS, "brick_build"]
    q = {}
    apply_vehicle_filters(q, [], style="brick_build")
    assert q["art_style"] == {"$in": ["brick_build"]}
    assert expand_style_filter(["custom"]) == ["custom"]


# ---------- prompt flags ----------

def test_default_and_locked_backgrounds():
    locked = {sid for sid, st in STYLES.items() if st.get("locked_bg")}
    assert locked == set(TECHNICAL_IDS) | {"wood_burn", "scrimshaw", "stone_relief"}
    labels = {sid: STYLES[sid]["default_bg"]["label"] for sid in NEW_LOOKS}
    assert labels["tattoo_flash"] == "Aged paper" and labels["sunday_funnies"] == "Newsprint"
    assert labels["claymation"] == "Pastel set" and labels["graffiti"] == "Brick wall"
    assert labels["scrimshaw"] == "Bone-white" and labels["embroidered_patch"] == "Cream twill"
    # Locked look ignores a requested background; a default look uses its own backdrop.
    p = _prompt("scrimshaw", background={"mode": "color", "color": "#FF0000"})
    assert "bone-white surface" in p and "#FF0000" not in p
    assert STYLES["tattoo_flash"]["default_bg"]["clause"] in _prompt("tattoo_flash")


def test_one_colour_looks_drop_paint_colour():
    one = {sid for sid, st in STYLES.items() if st.get("one_colour")}
    assert one == {"woodcut_print", "wood_burn", "scrimshaw", "stone_relief"}
    for sid in one:
        for mode in ("faithful", "painted"):
            p = _prompt(sid, render_mode=mode)
            assert "Red" not in p.split() and "keep its true paint colour" not in p
            assert "including any two-tone" not in p and "body-coloured" not in p, sid
    assert "Red" in _prompt("graffiti").split()


def test_prompt_wording_rules():
    for sid in NEW_LOOKS:
        p = _prompt(sid)
        assert "lego" not in p.lower() and "ivory" not in p.lower(), sid
        assert "no readable text" in p or "no added text" in p, sid
    assert "bone-white surface" in STYLES["scrimshaw"]["style_clause"]


def test_tattoo_flash_is_vehicle_only():
    clause = STYLES["tattoo_flash"]["style_clause"]
    assert "add NO extra motifs" in clause
    for word in ("banners", "stars", "roses", "swallows", "daggers", "hearts", "scrolls"):
        assert f"no {word}" in clause or f", {word}" in clause, word  # only ever forbidden
    assert "decorative" not in clause and "around the vehicle" not in clause
    assert "flash sheet" not in STYLES["tattoo_flash"]["persona"]


def test_full_bleed_wording_for_trimmed_backdrops():
    for sid in ("tattoo_flash", "wood_burn", "scrimshaw", "stone_relief"):
        assert STYLES[sid].get("trim_panel"), sid
        p = _prompt(sid)
        assert "no border, frame, card, inset panel, vignette or margin" in p, sid
    for sid in ("wood_burn", "scrimshaw", "stone_relief"):
        assert "fills the whole frame" in STYLES[sid]["style_clause"] or "fills the whole " in STYLES[sid]["style_clause"]


def test_embroidered_patch_fill_is_member_choice_on_fixed_denim():
    st = STYLES["embroidered_patch"]
    assert not st.get("locked_bg") and st.get("patch_surround")
    p = _prompt("embroidered_patch", background={"mode": "color", "color": "#C0392B"})
    assert "#C0392B" in p and "denim-blue twill" in p and "never replaced by that fill" in p
    p = _prompt("embroidered_patch")
    assert "cream twill (around #F1E6CF)" in p and "denim-blue twill" in p
    from services.ai import sprite_panel_tone
    assert sprite_panel_tone(st) is None, "a patch is an inset by design: never trimmed"


def _inset_render(swatch, margin=(255, 255, 255), size=(600, 560)):
    """Fake model output: the backdrop drawn as an inset panel (with grain) on a margin, plus a vehicle."""
    import random
    from PIL import Image, ImageDraw
    w, h = size
    img = Image.new("RGB", size, margin)
    sw = tuple(int(swatch[i:i + 2], 16) for i in (1, 3, 5))
    px = img.load()
    rnd = random.Random(7)
    for y in range(60, h - 60):
        for x in range(70, w - 70):
            g = rnd.randint(-14, 14) + (8 if (x // 9) % 3 == 0 else 0)  # grain
            px[x, y] = tuple(max(0, min(255, c + g)) for c in sw)
    ImageDraw.Draw(img).rectangle([200, 220, 400, 330], fill=(40, 30, 25))  # the vehicle
    return img


@pytest.mark.parametrize("sid,margin", [
    ("tattoo_flash", (255, 255, 255)), ("wood_burn", (250, 248, 244)),
    ("scrimshaw", (255, 255, 255)), ("scrimshaw", (40, 40, 44)), ("stone_relief", (236, 236, 236)),
])
def test_inset_panel_is_trimmed_to_full_bleed(sid, margin):
    import base64
    import io
    from PIL import Image
    from services.ai import sprite_panel_tone
    from services.sprites import finalize_sprite
    st = STYLES[sid]
    tone = sprite_panel_tone(st)
    assert tone == st["default_bg"]["swatch"]
    buf = io.BytesIO()
    _inset_render(tone, margin).save(buf, "PNG")
    out = finalize_sprite(buf.getvalue(), background={"mode": "default"}, panel_tone=tone)
    img = Image.open(io.BytesIO(base64.b64decode(out["sprite"].split(",", 1)[1]))).convert("RGB")
    w, h = img.size
    assert w == h
    sw = tuple(int(tone[i:i + 2], 16) for i in (1, 3, 5))
    edge = [img.getpixel((x, y)) for x in range(0, w, 7) for y in (0, h - 1)] + \
           [img.getpixel((x, y)) for y in range(0, h, 7) for x in (0, w - 1)]
    near = sum(1 for p in edge if sum((p[i] - sw[i]) ** 2 for i in range(3)) < 40 ** 2)
    assert near / len(edge) > 0.95, f"{sid}: backdrop must reach every edge ({near}/{len(edge)})"
    # Already full-bleed renders are left alone.
    buf = io.BytesIO()
    Image.new("RGB", (512, 512), sw).save(buf, "PNG")
    same = finalize_sprite(buf.getvalue(), background={"mode": "default"}, panel_tone=tone)
    img = Image.open(io.BytesIO(base64.b64decode(same["sprite"].split(",", 1)[1]))).convert("RGB")
    assert img.getpixel((0, 0)) == sw


# ---------- badges ----------

def test_badge_catalogue():
    from badges import BADGES
    by_id = {b["id"]: b for b in BADGES}
    for sid, name in NEW_LOOKS.items():
        assert by_id[f"style_{sid}"]["name"] == name and by_id[f"style_{sid}"]["tier"] == "bronze"
    for gid, name in GOLDS.items():
        assert by_id[f"style_{gid}"]["name"] == name and by_id[f"style_{gid}"]["tier"] == "gold"
    assert by_id["style_technical"]["description"] == "Render artwork in all five Technical looks."
    assert "style_custom" in by_id and by_id["style_custom"]["tier"] == "bronze"
    for bid in ("styles_3", "styles_5", "styles_all"):
        assert "style groups" in by_id[bid]["description"]
    assert "all 9 style groups" in by_id["styles_all"]["description"]


def _art(*styles):
    return [{"art_style": s, "sprite_status": "ok", "sprite_image": "x", "make": "Porsche", "model": s} for s in styles]


def test_per_look_gold_and_variety_rules():
    from badges import _art_style_badges, badge_progress
    e = _art_style_badges(_art("graffiti"))
    assert "style_graffiti" in e and "style_painted" not in e
    e = _art_style_badges(_art("wood_burn", "scrimshaw", "stone_relief"))
    assert {"style_wood_burn", "style_scrimshaw", "style_stone_relief", "style_carved_etched"} <= e
    # Pixel Art + Low-Poly 3D are one group.
    e = _art_style_badges(_art("pixel_art", "low_poly", "watercolour"))
    assert "styles_3" not in e
    assert "styles_3" in _art_style_badges(_art("pixel_art", "watercolour", "comic_ink"))
    nine = ["pixel_art", "watercolour", "comic_ink", "pop_art", "papercraft", "claymation", "wood_burn",
            "blueprint", "custom"]
    assert "styles_all" not in _art_style_badges(_art(*nine[:-1]))
    assert {"styles_3", "styles_5", "styles_all"} <= _art_style_badges(_art(*nine))
    prog = badge_progress(_art("pixel_art", "low_poly"), [], 0, 0, 0, [], looks_used=["scrimshaw"])
    assert prog["styles_all"] == {"current": 2, "target": 9}
    # History counts even after the artwork was replaced.
    assert "style_brick_build" in _art_style_badges([], looks_used=["brick_build"])


# ---------- apply_badges on seeded users (isolated DB) ----------

@pytest.fixture()
def users():
    ids = []

    def make(earned=(), **extra):
        uid = f"TEST_p22_{uuid.uuid4().hex[:10]}"
        ids.append(uid)

        async def _ins():
            c = AsyncIOMotorClient(MONGO_URL)
            await c[DB_NAME].users.insert_one({"user_id": uid, "email": f"{uid.lower()}@example.com",
                                               "name": "TEST P22", "earned_badges": list(earned), **extra})
            c.close()
        asyncio.run(_ins())
        return uid

    yield make

    async def _clean():
        c = AsyncIOMotorClient(MONGO_URL)
        await c[DB_NAME].users.delete_many({"user_id": {"$in": ids}})
        await c[DB_NAME].notifications.delete_many({"user_id": {"$in": ids}})
        await c[DB_NAME].notification_log.delete_many({"user_id": {"$in": ids}})
        await c[DB_NAME].car_records.delete_many({"user_id": {"$in": ids}})
        c.close()
    asyncio.run(_clean())


def _user(uid):
    async def _q():
        c = AsyncIOMotorClient(MONGO_URL)
        d = await c[DB_NAME].users.find_one({"user_id": uid}, {"_id": 0})
        c.close()
        return d
    return asyncio.run(_q())


def _notes(uid):
    async def _q():
        c = AsyncIOMotorClient(MONGO_URL)
        rows = await c[DB_NAME].notifications.find({"user_id": uid}, {"_id": 0, "title": 1}).to_list(50)
        c.close()
        return [r["title"] for r in rows]
    return asyncio.run(_q())


def test_retroactive_gold_and_no_revocation(users):
    from services.gamification import apply_badges
    old = ["style_papercraft", "style_stained_glass", "style_embroidered_patch", "styles_all", "styles_5",
           "style_pixel_art", "first_art"]
    uid = users(old)  # no artwork left at all: nothing may be revoked
    run_app_coro(lambda: apply_badges({"user_id": uid}))
    u = _user(uid)
    assert set(old) <= set(u["earned_badges"]), "earned art badges must never be revoked"
    assert "style_crafted" in u["earned_badges"], "Maker's Mark derives from already-earned per-look badges"
    assert "style_crafted" in u["badge_earned_at"]


def test_backfill_migration_and_profile_path(users):
    from services.gamification import award_style_golds, backfill_style_golds
    a = users(["style_wood_burn", "style_scrimshaw", "style_stone_relief"])
    b = users(["style_wood_burn", "style_scrimshaw"])
    run_app_coro(backfill_style_golds)
    assert "style_carved_etched" in _user(a)["earned_badges"]
    assert "style_carved_etched" not in _user(b)["earned_badges"]
    assert _notes(a) == ["Badge unlocked: Master Carver"]
    run_app_coro(backfill_style_golds)
    assert _notes(a) == ["Badge unlocked: Master Carver"], "never repeats"
    assert _notes(b) == []
    c = users(["style_claymation", "style_brick_build", "style_diecast_toy"])
    doc = _user(c)
    earned = run_app_coro(lambda: award_style_golds(doc))
    assert "style_toys_models" in earned and "style_toys_models" in _user(c)["earned_badges"]
    assert _notes(c) == ["Badge unlocked: Toy Box"]


def test_catch_up_notifies_silent_golds_exactly_once(users):
    from services.gamification import notify_silent_style_golds
    from services.notifications import notify_badges
    from badges import BADGES
    silent = users(["style_print", "style_technical", "style_pop_art"])  # gold awarded silently earlier
    told = users(["style_crafted"])
    run_app_coro(lambda: notify_badges(told, [b for b in BADGES if b["id"] == "style_crafted"]))
    run_app_coro(notify_silent_style_golds)
    run_app_coro(notify_silent_style_golds)
    assert _notes(silent) == ["Badge unlocked: Printmaker"], "one notice; Technical Virtuoso is not re-sent"
    assert _notes(told) == ["Badge unlocked: Maker's Mark"], "already told via the normal path: no repeat"


def test_note_art_look_tracks_every_look(users):
    from services.gamification import note_art_look
    uid = users(technical_looks_used=["blueprint"])

    async def _go():
        for s in ("graffiti", "xray_view", "bogus"):
            await note_art_look(uid, s)
    run_app_coro(_go)
    u = _user(uid)
    assert set(u["art_looks_used"]) == {"graffiti", "xray_view"}
    assert set(u["technical_looks_used"]) == {"blueprint", "xray_view"}, "legacy field kept and still written"
