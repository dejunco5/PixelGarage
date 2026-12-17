"""Tests for the new art-style badges (iteration 25).

Covers:
- GET /api/badges returns 182 badges and includes the new art-style ids
- GET /api/profile badges_total == len(badges) == 182
- A collected record with sprite_status='ok' + art_style='oil_painting' earns
  'first_art' and 'style_oil_painting' after a badge recompute (trigger via
  POST /api/garage/{id}/collect on a freshly-seeded uncollected spot).
- Variety milestones: 3/5/10 distinct styles unlock styles_3 / styles_5 / styles_all
  (Phase 22: distinct style groups, 9 incl. Custom), and progress exposes current/target under metric 'art_styles'.
- A record WITHOUT finished artwork (no sprite_status/sprite_image) must NOT
  earn its style badge even if art_style is set.
- Regression: GET /api/profile and GET /api/garage still 200 and existing badges
  are preserved; the keyless member still returns a valid profile shape.

Uses the preview-seeded `mobiletester@example.com` (no Gemini key — no real
renders, we seed sprite_status='ok' directly to exercise the badge path).
"""
import uuid
import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from tests.conftest import BASE_URL, MONGO_URL, DB_NAME, _run, login_session


MEMBER_EMAIL = "mobiletester@example.com"
MEMBER_PASS = "Mobile1234!"

ART_STYLE_IDS = [
    "pixel_art", "watercolour", "comic_ink", "oil_painting", "synthwave",
    "pencil_sketch", "papercraft", "low_poly", "pop_art", "blueprint", "custom",
]
NEW_BADGE_IDS = (
    ["first_art"]
    + [f"style_{s}" for s in ART_STYLE_IDS]
    + ["styles_3", "styles_5", "styles_all"]
)
# The catalogue keeps growing (e.g. CHANGELOG 2026-12-13 Toy/Fictional badge tracks, technical looks), so
# the API must expose exactly the server-side catalogue rather than a frozen count.
from badges import BADGES as _CATALOGUE  # noqa: E402

EXPECTED_BADGE_TOTAL = len(_CATALOGUE)


@pytest.fixture(scope="module")
def member_client():
    s = login_session(MEMBER_EMAIL, MEMBER_PASS)
    created_ids: list[str] = []
    s.created_ids = created_ids  # type: ignore[attr-defined]
    yield s

    async def _cleanup():
        if not created_ids:
            return
        c = AsyncIOMotorClient(MONGO_URL)
        try:
            await c[DB_NAME].car_records.delete_many({"id": {"$in": created_ids}})
        finally:
            c.close()
    _run(_cleanup())


def _mongo():
    return AsyncIOMotorClient(MONGO_URL)


async def _seed_record(user_id: str, **fields) -> str:
    """Insert a car_records doc directly. Default: collected, with sprite_status='ok'
    and a sprite_image. Pass sprite_image=None to simulate photo-only."""
    rid = str(uuid.uuid4())
    doc = {
        "id": rid,
        "user_id": user_id,
        "make": f"TEST_Make_{rid[:6]}",
        "model": f"TEST_Model_{rid[:6]}",
        "vehicle_type": "Car",
        "color": "Red",
        "owned": False,
        "collected": True,
        "created_at": "2026-12-15T00:00:00+00:00",
        "original_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
        "sprite_image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
        "sprite_status": "ok",
        "art_style": "pixel_art",
    }
    doc.update(fields)
    if doc.get("sprite_image") is None:
        doc.pop("sprite_image")
    if doc.get("sprite_status") is None:
        doc.pop("sprite_status")
    c = _mongo()
    try:
        await c[DB_NAME].car_records.insert_one(doc)
    finally:
        c.close()
    return rid


def seed(client, **fields) -> str:
    rid = _run(_seed_record(client.user_id, **fields))
    client.created_ids.append(rid)
    return rid


def _profile(client):
    r = client.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200, f"profile failed: {r.status_code} {r.text}"
    return r.json()


def _badge(prof, bid):
    for b in prof["badges"]:
        if b["id"] == bid:
            return b
    raise AssertionError(f"badge {bid} missing from profile")


def _trigger_recompute(client):
    """Create a fresh UNCOLLECTED spot, then POST /collect — that calls apply_badges.
    Returns the newly-collected record id (added to the cleanup list)."""
    rid = _run(_seed_record(
        client.user_id,
        collected=False,
        sprite_image=None,
        sprite_status=None,
        art_style=None,
    ))
    client.created_ids.append(rid)
    r = client.post(f"{BASE_URL}/api/garage/{rid}/collect", json={})
    assert r.status_code == 200, f"collect failed: {r.status_code} {r.text}"
    return rid


# ---------- Catalogue ----------

def test_badges_catalogue_includes_14_new_art_style_badges(member_client):
    r = member_client.get(f"{BASE_URL}/api/badges")
    assert r.status_code == 200
    badges = r.json()
    assert isinstance(badges, list)
    assert len(badges) == EXPECTED_BADGE_TOTAL, f"expected {EXPECTED_BADGE_TOTAL} badges, got {len(badges)}"
    ids = {b["id"] for b in badges}
    for bid in NEW_BADGE_IDS:
        assert bid in ids, f"missing badge {bid}"
    # Spot-check icons
    icons = {b["id"]: b["icon"] for b in badges}
    assert icons["style_pixel_art"] == "Grid3x3"
    assert icons["style_watercolour"] == "Droplet"
    assert icons["style_comic_ink"] == "Brush"
    assert icons["style_pencil_sketch"] == "Pencil"
    assert icons["style_papercraft"] == "Scissors"
    assert icons["style_low_poly"] == "Triangle"
    assert icons["style_pop_art"] == "LayoutGrid"
    assert icons["style_blueprint"] == "Ruler"
    assert icons["style_custom"] == "Wand2"


def test_profile_badges_total_matches_catalogue(member_client):
    prof = _profile(member_client)
    assert prof["stats"]["badges_total"] == EXPECTED_BADGE_TOTAL
    assert len(prof["badges"]) == EXPECTED_BADGE_TOTAL


# ---------- Single-style earn via recompute ----------

def test_oil_painting_art_earns_first_art_and_style_oil_painting(member_client):
    seed(member_client, art_style="oil_painting", sprite_status="ok")
    _trigger_recompute(member_client)
    prof = _profile(member_client)

    first_art = _badge(prof, "first_art")
    oil = _badge(prof, "style_oil_painting")
    assert first_art["earned"] is True, "first_art should be earned after a sprite_status=ok record exists"
    assert oil["earned"] is True, "style_oil_painting should be earned for art_style=oil_painting"


# ---------- Variety milestones + progress ----------

def _earn_distinct_styles(client, styles):
    for s in styles:
        seed(client, art_style=s, sprite_status="ok")
    _trigger_recompute(client)


def test_variety_milestone_3_styles(member_client):
    # Add enough DISTINCT styles to make the member's total >=3 distinct.
    # Prior test added oil_painting (Painted); add Drawn & Inked + Digital => >=3 style groups.
    _earn_distinct_styles(member_client, ["watercolour", "comic_ink", "synthwave"])
    prof = _profile(member_client)
    s3 = _badge(prof, "styles_3")
    assert s3["earned"] is True, "styles_3 should be earned with >=3 distinct styles"
    assert s3["progress"]["target"] == 3
    assert s3["progress"]["current"] >= 3

    # Still below 5 distinct — styles_5 should not yet be earned
    s5 = _badge(prof, "styles_5")
    assert s5["progress"]["target"] == 5
    # If current < 5, not earned. (Allow for earlier tests seeding extras.)
    if s5["progress"]["current"] < 5:
        assert s5["earned"] is False


def test_variety_milestone_5_styles(member_client):
    # Push to 5 distinct styles.
    _earn_distinct_styles(member_client, ["pencil_sketch", "pop_art", "papercraft"])  # + Print, Crafted
    prof = _profile(member_client)
    s5 = _badge(prof, "styles_5")
    assert s5["earned"] is True, "styles_5 should be earned with >=5 distinct styles"
    assert s5["progress"]["target"] == 5
    assert s5["progress"]["current"] >= 5

    s_all = _badge(prof, "styles_all")
    assert s_all["progress"]["target"] == 9
    if s_all["progress"]["current"] < 9:
        assert s_all["earned"] is False


def test_variety_milestone_all_9_style_groups_including_custom(member_client):
    # Phase 22: variety counts style groups. Fill the remaining groups (Toys & Models, Carved & Etched,
    # Technical, Custom); low_poly is Digital, so it adds no group.
    _earn_distinct_styles(member_client, ["low_poly", "claymation", "wood_burn", "blueprint", "custom"])
    prof = _profile(member_client)
    s_all = _badge(prof, "styles_all")
    assert s_all["progress"]["target"] == 9
    assert s_all["progress"]["current"] == 9, f"expected 9 style groups, got {s_all['progress']['current']}"
    assert s_all["earned"] is True, "styles_all should be earned once all 9 style groups are present"
    # custom counts
    assert _badge(prof, "style_custom")["earned"] is True


# ---------- Photo-only record must NOT earn a style badge ----------

def test_photo_only_record_does_not_earn_style_badge(member_client):
    # Fresh throwaway member in isolated namespace would be ideal, but we're
    # asserting a negative on a *new* style id that none of the prior records
    # in this run used. We can't reuse any of the 10 real styles since the
    # module already earned them. Instead: assert that a photo-only record
    # with a style the user does NOT otherwise have does not flip its badge.
    # Approach: pick an unused "fake" style id — evaluate_badges only honours
    # ids in _ART_STYLE_IDS, so passing e.g. 'not_a_real_style' is ignored by
    # the badge code (safer than relying on which of the 10 isn't present).
    # Seed photo-only with art_style='oil_painting' (already earned) and
    # verify that removing/not having art of a given style would leave its
    # badge unearned. Direct seed check via a scratch user_id is overkill; we
    # instead exercise the _art_style_badges logic from evaluate_badges directly.
    from badges import _art_style_badges
    earned = _art_style_badges([
        # photo-only: no sprite_status, no sprite_image
        {"art_style": "oil_painting"},
    ])
    assert "first_art" not in earned
    assert "style_oil_painting" not in earned
    # Positive control: same record WITH sprite_status does earn it
    earned2 = _art_style_badges([
        {"art_style": "oil_painting", "sprite_status": "ok"},
    ])
    assert "first_art" in earned2
    assert "style_oil_painting" in earned2


# ---------- Regression: profile + garage still 200, existing badges preserved ----------

def test_profile_and_garage_regression(member_client):
    r = member_client.get(f"{BASE_URL}/api/profile")
    assert r.status_code == 200
    prof = r.json()
    # Existing scan/type badges still in the catalogue
    ids = {b["id"] for b in prof["badges"]}
    for legacy in ("first_scan", "scans_5", "type_car_1", "unique_5", "first_route"):
        assert legacy in ids, f"regression: legacy badge {legacy} missing"

    g = member_client.get(f"{BASE_URL}/api/garage")
    assert g.status_code == 200
    assert isinstance(g.json(), list)
