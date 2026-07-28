import os
from motor.motor_asyncio import AsyncIOMotorClient
from .config import MONGO_URL, DB_NAME

if MONGO_URL.startswith("mongomock://"):
    # Local-dev-only in-memory stand-in (no persistence, partial aggregation
    # support) for environments that can't reach a real MongoDB server.
    from mongomock_motor import AsyncMongoMockClient
    client = AsyncMongoMockClient()
else:
    # Explicit pool sizing keeps total DB connections predictable when the backend
    # is scaled out: total = replicas * workers * maxPoolSize. This caps the app's
    # connection appetite so it can't exhaust the database's connection limit. Tune
    # via env if a specific tier needs more/fewer.
    client = AsyncIOMotorClient(
        MONGO_URL,
        maxPoolSize=int(os.environ.get("MONGO_MAX_POOL_SIZE", "50")),
        minPoolSize=int(os.environ.get("MONGO_MIN_POOL_SIZE", "0")),
        maxIdleTimeMS=int(os.environ.get("MONGO_MAX_IDLE_MS", "60000")),
    )
db = client[DB_NAME]
