import uuid
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, APIRouter
from starlette.middleware.cors import CORSMiddleware

import auth as auth_mod
from core.db import client, db
from core.config import CORS_ORIGINS, ADMIN_EMAIL, ADMIN_PASSWORD
from routes.auth import router as auth_router
from routes.scan import router as scan_router
from routes.garage import router as garage_router
from routes.profile import router as profile_router
from routes.vehicle import router as vehicle_router
from routes.community import router as community_router
from routes.payments import router as payments_router
from routes.trips import router as trips_router

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI()
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "Pixel Garage API"}


for r in (auth_router, scan_router, garage_router, profile_router,
          vehicle_router, community_router, payments_router, trips_router):
    api_router.include_router(r)

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await db.users.create_index("user_id", unique=True)
    await db.user_sessions.create_index("session_token", unique=True)
    await db.car_records.create_index("user_id")
    await db.car_records.create_index("created_at")
    await db.car_records.create_index(
        [("make", "text"), ("model", "text"), ("color", "text"),
         ("body_type", "text"), ("user_name", "text")],
        name="record_text",
    )
    await db.login_attempts.create_index("identifier")
    await db.routes.create_index("user_id")
    await db.routes.create_index("created_at")
    # Seed a demo email/password account for testing.
    if ADMIN_EMAIL and ADMIN_PASSWORD:
        existing = await db.users.find_one({"email": ADMIN_EMAIL.lower()})
        if not existing:
            await db.users.insert_one({
                "user_id": f"user_{uuid.uuid4().hex[:12]}",
                "email": ADMIN_EMAIL.lower(),
                "name": "Demo Driver",
                "picture": None,
                "password_hash": auth_mod.hash_password(ADMIN_PASSWORD),
                "auth_provider": "email",
                "earned_badges": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        elif existing.get("password_hash") and not auth_mod.verify_password(ADMIN_PASSWORD, existing["password_hash"]):
            await db.users.update_one(
                {"email": ADMIN_EMAIL.lower()},
                {"$set": {"password_hash": auth_mod.hash_password(ADMIN_PASSWORD)}},
            )


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
