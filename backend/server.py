import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

import auth as auth_mod
from core.db import client, db
from core.config import CORS_ORIGINS, BOOTSTRAP_ADMIN_EMAIL, IS_LOCAL_DEV, APP_URL
from routes.auth import router as auth_router
from routes.scan import router as scan_router
from routes.garage import router as garage_router
from routes.sprite_drafts import router as sprite_drafts_router
from routes.whats_new import router as whats_new_router
from routes.profile import router as profile_router
from routes.vehicle import router as vehicle_router
from routes.community import router as community_router
from routes.trips import router as trips_router
from routes.share import router as share_router
from routes.support import router as support_router
from routes.admin import router as admin_router
from routes.quests import router as quests_router
from routes.notifications import router as notifications_router
from routes.push import router as push_router
from routes.social import router as social_router
from routes.geo import router as geo_router
from routes.themes import router as themes_router
from routes.avatars import router as avatars_router
from routes.events import router as events_router
from routes.event_photos import router as event_photos_router
from routes.landmarks import router as landmarks_router
from routes.landmark_suggestions import router as landmark_suggestions_router
from routes.comments import router as comments_router
from routes.hunts import router as hunts_router
from routes.media import router as media_router
from routes.news import router as news_router
from routes.admin_news import router as admin_news_router
from routes.encyclopedia import router as encyclopedia_router
from routes.capture import router as capture_router
from routes.mapview import router as mapview_router
from core.backup import start_backup_scheduler
from core.digest import start_engagement_scheduler

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await _run_startup()
    yield
    _run_shutdown()


# Preview/local: schema under /api so testers reach it through the ingress; production unchanged.
app = FastAPI(lifespan=lifespan, openapi_url="/api/openapi.json" if IS_LOCAL_DEV else "/openapi.json")
api_router = APIRouter(prefix="/api")


@app.get("/health")
async def health():
    """Lightweight liveness/readiness probe (hit by the pod's nginx /health).
    Must return instantly so a slow background task never flaps the probe."""
    return {"status": "ok"}


@api_router.get("/")
async def root():
    return {"message": "Art Garage API"}


for r in (auth_router, scan_router, garage_router, sprite_drafts_router, whats_new_router, profile_router,
          vehicle_router, community_router, trips_router,
          share_router, support_router, admin_router, quests_router,
          notifications_router, geo_router, themes_router, avatars_router, events_router,
          push_router, social_router, hunts_router, media_router,
          news_router, admin_news_router, encyclopedia_router, capture_router, event_photos_router, comments_router, mapview_router, landmarks_router,
          landmark_suggestions_router):
    api_router.include_router(r)

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    # With a wildcard origin, never let other sites make signed-in (cookie) reads.
    # The app itself is same-origin, so it's unaffected either way.
    allow_credentials="*" not in [o.strip() for o in CORS_ORIGINS],
    # In PREVIEW only, also allow this app's own preview address (APP_URL), which
    # Emergent serves on a different host from the API. Production stays locked
    # to the explicit CORS_ORIGINS.
    allow_origins=CORS_ORIGINS + ([APP_URL] if IS_LOCAL_DEV else []),
    allow_methods=["*"],
    expose_headers=["X-CSRF-Token"],
    allow_headers=["*"],
)

# Guest/demo sessions are read-only. Block state-changing requests (except leaving
# demo or upgrading to a real account) so demo visitors can't mutate data.
_GUEST_WRITE_ALLOW = {
    "/api/auth/logout", "/api/auth/register", "/api/auth/login",
    "/api/auth/demo", "/api/support/dmca",
    "/api/auth/verify-email", "/api/auth/resend-verification",
    "/api/auth/forgot-password", "/api/auth/reset-password",
    # Email-change confirm/cancel links, authorised by single-use hashed tokens.
    "/api/auth/confirm-email-change", "/api/auth/cancel-email-change",
    # Second login step: authenticated by the short-lived HttpOnly mfa_pending
    # cookie + challenge, not a session (none exists until MFA passes).
    "/api/auth/mfa/verify",
    "/api/support/contact", "/api/support/bug",
    # Login-free, signed-token unsubscribe confirmation POST (RFC 8058 one-click).
    # Authenticated by the HMAC token in the URL, not a browser session/CSRF.
    "/api/email/unsubscribe",
    # Login-free 'that wasn't me' security action, authorised by a signed
    # single-use token in the URL (not a session/CSRF).
    "/api/auth/security/not-me",
    # Read-only info lookup (only upserts a shared cache) — needed so demo
    # visitors can view populated vehicle detail pages.
    "/api/vehicle-info",
}


# Guest-allowed writes that are still CSRF-checked when a browser session cookie is present.
_CSRF_FOR_SIGNED_IN = {"/api/vehicle-info", "/api/support/contact", "/api/support/bug", "/api/support/dmca"}


@app.middleware("http")
async def demo_readonly(request, call_next):
    if (
        request.method in {"POST", "PUT", "DELETE", "PATCH"}
        and request.url.path.startswith("/api/")
        and request.url.path not in _GUEST_WRITE_ALLOW
    ):
        token = request.cookies.get(auth_mod.COOKIE_NAME)
        # Default-deny: a write is only allowed for a valid, non-guest session.
        # Anonymous (no token) and guest sessions are hard-blocked here, so a
        # missed optional_user conversion can never open an anonymous write hole.
        allowed = False
        if token:
            session = await db.user_sessions.find_one(
                {"session_token": auth_mod.hash_token(token)}, {"user_id": 1}
            )
            if session:
                u = await db.users.find_one({"user_id": session["user_id"]}, {"is_guest": 1})
                if u and not u.get("is_guest"):
                    allowed = True
        if not allowed:
            return JSONResponse(
                status_code=403,
                content={
                    "detail": "Create a free account to do this.",
                    "code": "demo_readonly",
                },
            )
        # CSRF double-submit check for browser (cookie) auth.
        if token and not _csrf_ok(request):
            return _CSRF_FAILED()
    elif (
        request.url.path in _CSRF_FOR_SIGNED_IN
        and request.method in {"POST", "PUT", "DELETE", "PATCH"}
        and request.cookies.get(auth_mod.COOKIE_NAME)
        and not _csrf_ok(request)
    ):
        # Open to guests, but a signed-in browser session still needs the CSRF token.
        return _CSRF_FAILED()
    return await call_next(request)


def _csrf_ok(request) -> bool:
    csrf_cookie = request.cookies.get(auth_mod.CSRF_COOKIE_NAME)
    csrf_header = request.headers.get(auth_mod.CSRF_HEADER_NAME) or request.headers.get("X-XSRF-TOKEN")
    return auth_mod.constant_time_equals(csrf_cookie, csrf_header)


def _CSRF_FAILED():
    return JSONResponse(
        status_code=403,
        content={"detail": "Your session needs a refresh — please sign in again.", "code": "csrf_failed"},
    )


# Global security response headers. HSTS is safe here (all traffic is HTTPS via
# the ingress and production is HTTPS-only). The CSP is conservative: the API
# serves JSON plus a few self-contained HTML pages (unsubscribe confirmation,
# crawler share pages that fall back to <meta refresh> for redirects).
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-Permitted-Cross-Domain-Policies": "none",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'none'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    ),
}


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    for k, v in _SECURITY_HEADERS.items():
        response.headers.setdefault(k, v)
    return response


async def _drop_ttl(coll, field):
    """History records are kept: remove any old auto-expiry index on `field` (drops the index only, never data)."""
    for name, info in (await coll.index_information()).items():
        if info.get("expireAfterSeconds") is not None and info.get("key") == [(field, 1)]:
            await coll.drop_index(name)


async def _migrate_diecast_type():
    """Diecast became the Toy label (owner 2026-12-13): flag is_toy and take the depicted
    vehicle's type from a real record/entry of the same make+model, else Car. Idempotent."""
    real_types = {}
    for coll in (db.vehicle_info, db.car_records):
        async for r in coll.find({"vehicle_type": {"$nin": ["Diecast", "None", None]}},
                                 {"_id": 0, "make": 1, "model": 1, "vehicle_type": 1}):
            real_types.setdefault(f"{r.get('make')}|{r.get('model')}".lower(), r["vehicle_type"])
    for coll, extra in ((db.car_records, {"is_toy": True}), (db.vehicle_info, {"type_key": "diecast"})):
        async for r in coll.find({"vehicle_type": "Diecast"}, {"_id": 1, "make": 1, "model": 1}):
            vt = real_types.get(f"{r.get('make')}|{r.get('model')}".lower(), "Car")
            await coll.update_one({"_id": r["_id"]}, {"$set": {"vehicle_type": vt, **extra}})
    await db.news_sources.update_many({"vehicle_type": "Diecast"}, {"$set": {"vehicle_type": "Car"}})



async def _drop_private_vehicle_notes():
    """The legacy owner-only note store is gone (fresh DB 2026-12-14); drop it if it's still there and empty."""
    if "vehicle_private_notes" not in await db.list_collection_names():
        return
    if await db.vehicle_private_notes.estimated_document_count():
        logger.warning("vehicle_private_notes is not empty; left in place")
        return
    await db.vehicle_private_notes.drop()


async def _rename_approx_events():
    """Approx events made before area naming may still publish the host's venue as their
    name; rename them to the nearby area. Retries on later startups if the lookup fails."""
    from routes.geo import area_label
    async for e in db.events.find({"location.precision": "obscured", "location.area_named": {"$ne": True}},
                                  {"_id": 1, "location": 1}):
        loc = e.get("location") or {}
        if loc.get("lat") is None or loc.get("lng") is None:
            continue
        name = await area_label(loc["lat"], loc["lng"])
        upd = {"location.name": name}
        if name != "Approximate area":
            upd["location.area_named"] = True
        await db.events.update_one({"_id": e["_id"]}, {"$set": upd})
        await asyncio.sleep(1.1)  # Nominatim usage policy: max 1 request/second



async def _m_aircraft():
    # Airplane + Helicopter merged into Aircraft (owner 2026-12-13).
    for coll in (db.car_records, db.vehicle_info):
        await coll.update_many({"vehicle_type": {"$in": ["Airplane", "Helicopter"]}}, {"$set": {"vehicle_type": "Aircraft"}})
    await db.news_sources.update_many({"vehicle_type": {"$in": ["Airplane", "Helicopter"]}}, {"$set": {"vehicle_type": "Aircraft"}})


async def _m_map_cells_v2():
    # One cell doc per (zoom, cell) for all kinds now (one clustering pass): drop the per-layer pyramid; it rebuilds.
    await db.map_cells.drop()
    await db.map_cells.create_index([("z", 1), ("lat", 1), ("lng", 1)], name="map_cells_zoom")
    await db.precomputed.delete_one({"_id": "map:cells"})


async def _boot_orphan_sweep():
    """Recurring maintenance, every boot (not a migration): drop comments/hearts whose parent is gone.
    Background, under a lease so only one replica sweeps."""
    from core.leases import acquire, release
    from services.comments import purge_orphan_comments
    if not await acquire("boot_orphan_sweep", 300):
        return
    try:
        await purge_orphan_comments()
    except Exception as e:
        logging.getLogger("startup").error("orphan sweep failed: %s", e)
    finally:
        await release("boot_orphan_sweep")


async def _m_visibility_two_levels():
    # Two visibility levels (owner 2026-12-13): old "unlisted" is now "private" (link-only).
    for coll in (db.car_records, db.routes, db.events):
        await coll.update_many({"visibility": "unlisted"}, {"$set": {"visibility": "private"}})
    priv_vehicles = await db.car_records.distinct("id", {"visibility": "private"})
    if priv_vehicles:
        await db.routes.update_many({"vehicle.id": {"$in": priv_vehicles}, "vehicle_private": {"$ne": True}},
                                    {"$set": {"vehicle_private": True}})


async def _m_private_profiles():
    # Private-profile umbrella: flag existing private members' vehicles/routes.
    private_ids = await db.users.distinct("user_id", {"preferences.profileVisibility": "private"})
    if private_ids:
        for coll in (db.car_records, db.routes):
            await coll.update_many({"user_id": {"$in": private_ids}, "owner_private": {"$ne": True}},
                                   {"$set": {"owner_private": True}})


async def _m_login_attempts_ttl_field():
    # TTL needs a Date: stamp last_at on existing login_attempts from their ISO `last` (Phase 21).
    await db.login_attempts.update_many({"last_at": {"$exists": False}},
                                        [{"$set": {"last_at": {"$ifNull": [{"$toDate": "$last"}, "$$NOW"]}}}])


async def _m_spot_sort():
    # "Spotted" sorts: backfill spot_sort_at (spotted_at, else created_at) on older records.
    await db.car_records.update_many(
        {"spot_sort_at": {"$exists": False}},
        [{"$set": {"spot_sort_at": {"$ifNull": ["$spotted_at", "$created_at"]}}}],
    )


async def _m_session_ts():
    await db.user_sessions.update_many(
        {"expires_at_ts": {"$exists": False}, "expires_at": {"$type": "string"}},
        [{"$set": {"expires_at_ts": {"$toDate": "$expires_at"}}}],
    )


async def _m_heart_only():
    await db.reactions.update_many({"reaction": {"$ne": "heart"}}, {"$set": {"reaction": "heart"}})


async def _m_vi_mm_key():
    await db.vehicle_info.update_many({"make_model_key": {"$exists": False}}, [{"$set": {"make_model_key": {
        "$toLower": {"$concat": [{"$ifNull": ["$make", ""]}, "|", {"$ifNull": ["$model", ""]}]}}}}])


async def _m_grandfather_verified():
    await db.users.update_many(
        {"email_verified": {"$exists": False}}, {"$set": {"email_verified": True}}
    )


async def _m_car_geo():
    await db.car_records.update_many(
        {"lat": {"$ne": None}, "lng": {"$ne": None}, "geo": {"$exists": False}},
        [{"$set": {"geo": {"type": "Point", "coordinates": ["$lng", "$lat"]}}}],
    )


from core.migrations import events_derived, phase19_fields, routes_path, search_words_fields  # noqa: E402

async def _m_style_golds():
    from services.gamification import backfill_style_golds
    await backfill_style_golds()


async def _m_landmarks():
    from services.landmarks import import_landmarks
    await import_landmarks()


async def _m_route66_additions():
    from services.landmarks import import_landmarks, ROUTE66_FILE
    await import_landmarks(ROUTE66_FILE)  # upsert by id: idempotent


async def _m_landmark_label_fixes():
    from services.landmarks import apply_label_fixes
    await apply_label_fixes()


async def _m_no_value_country():
    from services.landmarks import clear_no_value_country
    await clear_no_value_country()


async def _m_landmarks_phase28():
    from services.landmarks import backfill_phase28
    await backfill_phase28()


async def _m_retire_spotlight_spotter():
    from services.gamification import remove_retired_badge
    await remove_retired_badge("spotlight_spotter")


async def _m_style_gold_notices():
    from services.gamification import notify_silent_style_golds
    await notify_silent_style_golds()


_ONE_TIME_MIGRATIONS = [
    ("2026-12-13_aircraft", _m_aircraft),
    ("2026-12-13_diecast_type", lambda: _migrate_diecast_type()),
    ("2026-12-13_drop_private_vehicle_notes", lambda: _drop_private_vehicle_notes()),
    ("2026-12-13_rename_approx_events", lambda: _rename_approx_events()),
    ("2026-12-13_visibility_two_levels", _m_visibility_two_levels),
    ("2026-12-13_private_profiles", _m_private_profiles),
    ("2026-12-17_phase19_fields", phase19_fields),
    ("2026-12-17_login_attempts_last_at", _m_login_attempts_ttl_field),
    ("2026-12-17_search_words", search_words_fields),
    ("2026-12-17_events_series_end", events_derived),
    ("2026-12-17_events_geo", events_derived),
    ("2026-12-17_routes_path", routes_path),
    ("2026-12-18_map_cells_v2", _m_map_cells_v2),
    ("2026-12-17_spot_sort_at", _m_spot_sort),
    ("2026-12-17_session_expiry_ts", _m_session_ts),
    ("2026-12-17_heart_only", _m_heart_only),
    ("2026-12-17_vehicle_info_mm_key", _m_vi_mm_key),
    ("2026-12-17_grandfather_verified", _m_grandfather_verified),
    ("2026-12-17_car_geo", _m_car_geo),
    ("2026-12-18_phase22_style_golds", _m_style_golds),
    ("2026-12-18_phase22_style_gold_notices", _m_style_gold_notices),
    ("2026-12-19_phase25_landmarks", _m_landmarks),
    ("2026-12-19_phase27_landmark_label_fixes", _m_landmark_label_fixes),
    ("2026-12-19_phase27_route66_additions", _m_route66_additions),
    ("2026-12-20_phase28_landmark_content", _m_landmarks_phase28),
    ("2026-12-20_phase28_no_value_country", _m_no_value_country),
    ("2026-12-21_retire_spotlight_spotter", _m_retire_spotlight_spotter),
]

async def _run_startup():
    try:
        from services.storage import storage_configured, check_connection_sync
        if storage_configured():
            await asyncio.to_thread(check_connection_sync)
            logger.info("Object storage initialized")
        else:
            logger.warning("Object storage not configured — STORAGE_* env vars unset")
    except Exception as e:
        logger.error(f"Object storage init failed: {e}")
    await db.users.create_index("email", unique=True)
    await db.users.create_index("user_id", unique=True)
    await db.user_sessions.create_index("session_token", unique=True)
    await db.car_records.create_index("user_id")
    await db.car_records.create_index("created_at")
    await db.car_records.create_index("is_toy", sparse=True)
    await db.car_records.create_index([("created_at", -1), ("id", -1)], name="feed_keyset")
    # One-time data migrations run once (version-flagged in `migrations`), in the background (Phase 21).
    from core.migrations import run_all
    asyncio.create_task(run_all(_ONE_TIME_MIGRATIONS))
    asyncio.create_task(_boot_orphan_sweep())
    from routes.whats_new import ensure_indexes as _whats_new_indexes
    await _whats_new_indexes()
    await db.car_records.create_index([("user_id", 1), ("spot_sort_at", -1)], name="garage_spotted")
    await db.car_records.create_index([("spot_sort_at", -1), ("id", -1)], name="feed_spotted")
    # Compound indexes for the hottest query shapes (feed/garage/community).
    await db.car_records.create_index(
        [("guest", 1), ("collected", 1), ("created_at", -1)], name="feed_recent"
    )
    await db.car_records.create_index(
        [("user_id", 1), ("collected", 1), ("created_at", -1)], name="garage_recent"
    )
    await db.car_records.create_index(
        [("user_id", 1), ("created_at", 1)], name="user_created"
    )
    await db.car_records.create_index(
        [("make", "text"), ("model", "text"), ("color", "text"),
         ("body_type", "text"), ("user_name", "text")],
        name="record_text",
    )
    await db.login_attempts.create_index("identifier")
    # Style-week render log (Phase 23): counted per look per week, kept 60 days.
    await db.art_renders.create_index([("style", 1), ("at", 1)])
    await db.art_renders.create_index([("user_id", 1), ("style", 1), ("at", 1)])
    await db.art_renders.create_index("created", expireAfterSeconds=60 * 24 * 3600, name="art_renders_ttl")
    await db.login_attempts.create_index("last_at", expireAfterSeconds=30 * 24 * 3600, name="login_attempts_ttl")
    # Word-prefix search indexes (Phase 21, REQ-248).
    await db.car_records.create_index("sw", name="vehicle_search_words")
    await db.routes.create_index("name_words", name="route_search_words")
    await db.users.create_index("name_words", name="user_search_words")
    await db.events.create_index([("status", 1), ("series_end", 1), ("visibility", 1)], name="events_list")
    await db.lb_ranks.create_index("board", name="lb_ranks_board")
    await db.events.create_index([("geo", "2dsphere")], name="events_geo")
    from services.landmarks import ensure_indexes as _landmark_indexes
    await _landmark_indexes()
    await db.map_cells.create_index([("z", 1), ("lat", 1), ("lng", 1)], name="map_cells_zoom")
    # Indexed lookups for resets and account erasure.
    await db.login_attempts.create_index("email", sparse=True)
    await db.moderation_appeals.create_index("user_id")
    await db.event_interest.create_index("user_id")
    await db.scan_jobs.create_index("user_id")
    await db.notifications.create_index("link", sparse=True)
    await db.email_outbox.create_index("to")
    # MFA login/setup challenges are short-lived tokens; auto-expire via TTL like
    # every other single-use token collection (email_verifications, password_resets, ...).
    await db.mfa_challenges.create_index("user_id", name="mfa_challenges_user")
    await db.mfa_challenges.create_index("expires_at", expireAfterSeconds=0, name="mfa_challenges_ttl")
    # Registration throttle records auto-expire after their window (+buffer).
    from core.config import REGISTER_WINDOW_MIN as _rw
    await db.register_attempts.create_index("ip")
    await db.register_attempts.create_index("ts", expireAfterSeconds=_rw * 60 + 600)
    await db.routes.create_index("user_id")
    await db.routes.create_index("created_at")
    # Prune old recognition events (kept only for monthly quota counting) after
    # ~100 days so the collection can't grow unbounded. TTL needs a BSON Date.
    await _drop_ttl(db.scan_events, "ts")
    await db.scan_events.create_index("ts")
    await db.scan_jobs.create_index("id", unique=True)
    await _drop_ttl(db.scan_jobs, "ts")
    await db.scan_jobs.create_index("ts")
    await db.routes.create_index(
        [("user_id", 1), ("created_at", -1)], name="routes_user_recent"
    )
    await db.routes.create_index(
        [("guest", 1), ("created_at", -1)], name="routes_feed_recent"
    )
    await db.notifications.create_index("user_id")
    await db.notifications.create_index([("user_id", 1), ("created_at", -1)])
    await db.notification_log.create_index([("user_id", 1), ("dedupe_key", 1)], unique=True, name="notif_log_dedupe")
    await db.push_subscriptions.create_index([("user_id", 1), ("endpoint", 1)], unique=True)
    await db.follows.create_index([("follower_id", 1), ("following_id", 1)], unique=True)
    await db.follows.create_index("following_id")
    await db.events.create_index("start_at")
    await db.events.create_index("creator_id")
    await db.events.create_index("status")
    await db.event_interest.create_index([("event_id", 1), ("user_id", 1)], unique=True)
    # Content lookups by public `id` are used everywhere (report create, admin
    # report summaries, detail pages). Without these, find_one({id}) scans.
    await db.car_records.create_index("id", name="car_records_id")
    await db.routes.create_index("id", name="routes_id")
    # Vehicle info page's routes list: owner + vehicle, newest drive first.
    await db.routes.create_index([("user_id", 1), ("vehicle.id", 1), ("driven_at", -1)], name="routes_owner_vehicle_driven")
    await db.events.create_index("id", name="events_id")
    # Content reports (vehicles/routes/events). Empty at first, but every query
    # shape needs an index once flags accumulate:
    #  - dedupe upsert + clear/reopen match on (target_type,target_id,reporter_id)
    #  - admin list + counts filter by archived, newest-first
    #  - cascade delete (account removal) matches target_id or reporter_id alone
    await db.content_reports.create_index(
        [("target_type", 1), ("target_id", 1), ("reporter_id", 1)],
        name="report_dedupe", unique=True,
    )
    await db.content_reports.create_index([("archived", 1), ("created_at", -1)], name="report_open")
    await db.content_reports.create_index("target_id", name="report_target")
    await db.content_reports.create_index("reporter_id", name="report_reporter")
    # Sessions grow with every login; lock/delete-user delete_many({user_id}).
    await db.user_sessions.create_index("user_id", name="sessions_user")
    # TTL on the BSON Date mirror of expires_at (legacy backfill: migrations); app-level expiry stays authoritative.
    await db.user_sessions.create_index("expires_at_ts", expireAfterSeconds=0, name="sessions_ttl")
    # delete-user cascade purges these by user_id.
    await db.event_checkins.create_index("user_id", name="checkins_user")
    # Anti-abuse throttle events for AI endpoints; auto-expire after the window.
    await db.ai_rate_events.create_index([("user_id", 1), ("ts", -1)], name="ai_rate_user")
    await db.ai_rate_events.create_index([("ip", 1), ("ts", -1)], name="ai_rate_ip")
    await db.ai_rate_events.create_index("ts", expireAfterSeconds=1800, name="ai_rate_ttl")
    # Support/bug/DMCA anti-spam throttle events; auto-expire after their window.
    await db.support_rate_events.create_index("ip", name="support_rate_ip")
    await db.support_rate_events.create_index("ts", expireAfterSeconds=3600 + 600, name="support_rate_ttl")
    await db.geo_rate_events.create_index([("ip", 1), ("ts", -1)], name="geo_rate_ip")
    await db.geo_rate_events.create_index("ts", expireAfterSeconds=1800, name="geo_rate_ttl")
    # Forgot-password anti-abuse throttle events; auto-expire after their window.
    await db.forgot_pw_rate_events.create_index("ip", name="forgot_pw_rate_ip")
    await db.forgot_pw_rate_events.create_index("ts", expireAfterSeconds=3600 + 600, name="forgot_pw_rate_ttl")

    await db.resend_verify_rate_events.create_index("ip", name="resend_verify_rate_ip")
    await db.resend_verify_rate_events.create_index("ts", expireAfterSeconds=3600 + 600, name="resend_verify_rate_ttl")
    # Remembered devices (new-device login alerts). Recognised by a signed cookie.
    await db.known_devices.create_index([("user_id", 1), ("device_id", 1)], unique=True, name="known_device")
    await db.known_devices.create_index("user_id", name="known_device_user")
    # One-time 'that wasn't me' security-action tokens; auto-expire via TTL.
    await db.alert_tokens.create_index("nonce", name="alert_token_nonce")
    await db.alert_tokens.create_index("user_id", name="alert_token_user")
    await db.alert_tokens.create_index("expires_at_ts", expireAfterSeconds=0, name="alert_token_ttl")
    # Security audit trail (failed logins, lockouts, revoke-all, password change);
    # retained ~90 days then auto-pruned.
    await db.security_events.create_index("event", name="security_event_type")
    await _drop_ttl(db.security_events, "created_at")
    await db.security_events.create_index("created_at", name="security_event_created")
    # Admin IP blocklist: unique per IP, auto-expires via TTL on expires_at.
    await db.blocked_ips.create_index("ip", unique=True, name="blocked_ips_ip")
    await _drop_ttl(db.blocked_ips, "expires_at")  # lookups already ignore expired blocks
    await db.blocked_ips.create_index("expires_at", name="blocked_ips_expires")
    # Email verification tokens: looked up by hash, auto-expire via TTL.
    await db.email_verifications.create_index("token_hash", name="email_verify_token")
    await db.email_verifications.create_index("user_id", name="email_verify_user")
    await db.email_verifications.create_index("expires_at_ts", expireAfterSeconds=0, name="email_verify_ttl")
    # Password reset tokens: looked up by hash, single-use, auto-expire via TTL.
    await db.password_resets.create_index("token_hash", name="pwreset_token")
    await db.password_resets.create_index("user_id", name="pwreset_user")
    await db.password_resets.create_index("expires_at_ts", expireAfterSeconds=0, name="pwreset_ttl")
    # Durable email outbox: worker polls (status, next_attempt_ts); sent/failed
    # rows self-purge via TTL on purge_at.
    await db.email_outbox.create_index([("status", 1), ("next_attempt_ts", 1)], name="outbox_due")
    await _drop_ttl(db.email_outbox, "purge_at")
    await db.email_outbox.create_index("purge_at", name="outbox_purge_at")
    # Rendered share-image cache (polaroid/collage PNG bytes); self-purge via TTL.
    await db.render_cache.create_index("key", unique=True, name="render_cache_key")
    await db.render_cache.create_index("user_id", name="render_cache_user")
    await db.email_changes.create_index("token_hash", name="email_changes_token")
    await db.email_changes.create_index("cancel_hash", name="email_changes_cancel")
    await db.email_changes.create_index("user_id", name="email_changes_user")
    await db.media_deletions.create_index([("status", 1), ("next_at", 1)], name="media_deletions_due")
    await db.media_deletions.create_index("id", name="media_deletions_id")
    await db.data_exports.create_index([("user_id", 1), ("created_at", -1)], name="exports_user_recent")
    await db.data_exports.create_index("id", name="exports_id")
    await db.event_checkins.create_index(
        [("event_id", 1), ("occurrence_date", 1), ("checked_in_at", -1)], name="checkins_event_occ")
    await db.car_records.create_index("share_id", sparse=True, name="car_records_share")
    await db.users.create_index("garage_share_id", sparse=True, name="users_garage_share")
    await db.users.create_index([("is_guest", 1), ("supporter_badge", 1)], name="users_supporter")
    await db.users.create_index([("is_guest", 1), ("gemini_api_key_enc", 1)], name="users_own_key")
    await db.email_outbox.create_index([("status", 1), ("created_at", -1)], name="outbox_status_created")
    await db.email_outbox.create_index([("created_at", -1)], name="outbox_created")
    await _drop_ttl(db.render_cache, "purge_at")
    await db.render_cache.create_index("purge_at", name="render_cache_purge_at")
    # Operational events (webhook failures, IP fail-open, refunds) for the admin
    # System panel; auto-expire after 30 days.
    await _drop_ttl(db.ops_events, "created_at")
    await db.ops_events.create_index("created_at", name="ops_events_created")
    # News-feed RSS sources, admin-manageable via routes/admin_news.py.
    # Per-id upsert (not "seed once if empty") so new DEFAULT_SOURCES entries
    # land on restart without clobbering existing admin edits — $setOnInsert
    # only applies to docs that don't exist yet.
    from services.news import DEFAULT_SOURCES, RETIRED_SOURCE_IDS
    # Unique index BEFORE seeding so two instances booting on an empty DB can't insert duplicates.
    await db.news_sources.create_index("id", unique=True, name="news_sources_id")
    for _src in DEFAULT_SOURCES:
        await db.news_sources.update_one(
            {"id": _src["id"]}, {"$setOnInsert": {**_src, "enabled": True}}, upsert=True,
        )
    # Soft-disable feeds retired for being permanently dead (applies the prune to
    # already-seeded deployments, since $setOnInsert above never touches them).
    # Reversible via the admin News panel; never hard-deleted.
    await db.news_sources.update_many(
        {"id": {"$in": RETIRED_SOURCE_IDS}}, {"$set": {"enabled": False}}
    )
    # Backfill vehicle_type on any docs seeded before that field existed.
    await db.news_sources.update_many(
        {"vehicle_type": {"$exists": False}}, {"$set": {"vehicle_type": "Car"}}
    )
    await db.news_sources.create_index("sort_order", name="news_sources_order")
    # Keep the news feed warm in the background so GET /api/news never triggers a
    # cold in-request build (34 RSS feeds + LLM dedup) that could exceed the edge
    # timeout and return an empty feed. Serve-stale-while-revalidate covers gaps.
    import asyncio as _asyncio
    from services.news import news_warmer_loop
    _asyncio.create_task(news_warmer_loop())
    from services.precompute import precompute_loop
    _asyncio.create_task(precompute_loop())
    # Vehicle Encyclopedia (db.vehicle_info): had NO indexes — the existing
    # upsert in routes/vehicle.py (match on `key`) was a full collection scan;
    # fixed here alongside the new browse/detail query indexes.
    await db.vehicle_info.create_index("key", unique=True, name="vehicle_info_key")
    await db.event_photos.create_index([("event_id", 1), ("created_at", -1)])
    await db.event_photos.create_index("user_id")
    await db.event_photo_hearts.create_index([("photo_id", 1), ("user_id", 1)], unique=True)
    await db.comments.create_index([("target_type", 1), ("target_id", 1), ("created_at", -1)])
    await db.comments.create_index([("user_id", 1), ("created_at", -1)])
    await db.comments.create_index("created_at")
    await db.comment_hearts.create_index([("comment_id", 1), ("user_id", 1)], unique=True)
    await db.comment_hearts.create_index("user_id")
    await db.comments.create_index("id", unique=True)
    await db.event_photos.create_index("id", unique=True)
    await db.event_photos.create_index([("event_id", 1), ("heart_count", -1), ("created_at", -1)])
    await db.event_photo_hearts.create_index("created_at")
    await db.event_photo_hearts.create_index("user_id")
    await db.notifications.create_index([("user_id", 1), ("dedupe_key", 1)])
    await db.notifications.create_index("actor_id", sparse=True)
    await db.user_blocks.create_index([("blocker_id", 1), ("blocked_id", 1)], unique=True)
    await db.vehicle_info.create_index(
        [("make_model_key", 1), ("trim_key", 1), ("gen_key", 1)], name="vehicle_info_identity"
    )
    await db.vehicle_info.create_index(
        [("year_start", 1), ("year_end", 1)], name="vehicle_info_year_fallback"
    )
    await db.vehicle_info.create_index("vehicle_type", name="vehicle_info_type")
    await db.vehicle_info.create_index("make", name="vehicle_info_make")
    await db.vehicle_info.create_index("created_at", name="vehicle_info_created")
    # Backs the encyclopedia's representative-image batched aggregate.
    await db.car_records.create_index(
        [("make", 1), ("model", 1), ("created_at", -1)], name="car_records_make_model_recent"
    )
    # Reactions grow fast (every heart/rock/eyes). Index the hot query shapes:
    # counts/summarize match (target_type,target_id); toggle + my-reaction add user_id.
    await db.reactions.create_index(
        [("target_type", 1), ("target_id", 1), ("user_id", 1)], name="reaction_target_user"
    )
    # Most-Loved aggregates all "heart" reactions grouped by target.
    await db.reactions.create_index([("reaction", 1)], name="reaction_kind")
    # delete-user / demo cleanup remove a user's reactions by user_id, which the
    # (target_type,target_id,user_id) index can't serve (user_id isn't a prefix).
    await db.reactions.create_index("user_id", name="reaction_user")
    # Phase 19 scaling indexes: stored heart_count ("Most loved", top hearts), filter fields + created_at
    # (feed / garage / encyclopedia filters and *-counts), route start points ($geoNear "nearest").
    await db.reactions.create_index([("target_type", 1), ("reaction", 1), ("target_id", 1)], name="reaction_type_kind_target")
    for coll in (db.car_records, db.routes, db.events):
        await coll.create_index([("heart_count", -1), ("created_at", -1), ("id", -1)], name="most_loved")
    await db.routes.create_index([("user_id", 1), ("heart_count", -1), ("created_at", -1)], name="routes_owner_loved")
    await db.car_records.create_index([("user_id", 1), ("heart_count", -1), ("created_at", -1)], name="garage_loved")
    for f in ("make_lc", "color", "art_style", "vehicle_type", "mm_key", "rarity_score", "is_toy", "is_fictional", "livery", "trim", "traits"):
        await db.car_records.create_index([(f, 1), ("created_at", -1)], name=f"filter_{f}")
    await db.car_records.create_index([("user_id", 1), ("make_lc", 1)], name="garage_make")
    await db.routes.create_index([("start", "2dsphere")], name="route_start")
    # Monthly quota counting: count scan_events by user within the current month.
    await db.scan_events.create_index(
        [("user_id", 1), ("created_at", 1)], name="scan_events_user_month"
    )
    await db.scan_events.create_index("job_id", name="scan_events_job")
    # 2dsphere index so the feed's "nearest" sort and the map viewport use the index (geo backfill: migrations).
    await db.car_records.create_index([("geo", "2dsphere")], name="car_geo")
    # NOTE: the seeded demo email/password account was removed permanently
    # (2026-07-23). No demo account is created on startup anymore.
    # Persist admin flag on the bootstrap admin account if it already exists.
    # (Even without this, that email is always treated as admin via user_is_admin.)
    if BOOTSTRAP_ADMIN_EMAIL:
        await db.users.update_one(
            {"email": BOOTSTRAP_ADMIN_EMAIL, "email_verified": True}, {"$set": {"is_admin": True}}
        )
    # Kick off the nightly MongoDB snapshot scheduler.
    start_backup_scheduler()
    # Kick off engagement notifications (Pro expiry, weekly recap, leaderboard).
    start_engagement_scheduler()
    from services.storage import start_deletion_retry
    start_deletion_retry()
    # Start the durable email outbox worker (retries + survives restarts).
    from services.email import start_email_worker
    start_email_worker()
    # Proactively fail + refund scans orphaned by a mid-flight restart.
    from routes.scan import start_scan_reaper
    start_scan_reaper()
    # Heartbeat: probe every integration periodically + auto-alert on down/degraded.
    from services.integrations_health import start_integrations_heartbeat
    start_integrations_heartbeat()
    from services.usage_limits import start_openai_usage_poller
    start_openai_usage_poller()
    # Dependency vulnerability monitor: alert when a new CVE/GHSA lands.
    from services.dependency_report import start_dep_vuln_monitor, start_weekly_dep_report
    start_dep_vuln_monitor()
    # Weekly admin email summarizing outdated packages + open OSV advisories.
    start_weekly_dep_report()


def _run_shutdown():
    from core.render_pool import shutdown_pool
    from core.executors import shutdown_io_executor
    from services.email import stop_email_worker
    from routes.scan import stop_scan_reaper
    from services.integrations_health import stop_integrations_heartbeat
    from services.dependency_report import stop_dep_vuln_monitor, stop_weekly_dep_report
    # Cancel background loops for a clean (double-processing-free) reload.
    stop_email_worker()
    stop_scan_reaper()
    stop_integrations_heartbeat()
    stop_dep_vuln_monitor()
    stop_weekly_dep_report()
    shutdown_pool()
    shutdown_io_executor()
    client.close()
