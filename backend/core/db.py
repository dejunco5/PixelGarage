import os
from motor.motor_asyncio import AsyncIOMotorClient
from .config import MONGO_URL, DB_NAME

# Explicit pool sizing keeps total DB connections predictable when the backend
# is scaled out: total = replicas * workers * maxPoolSize. This caps the app's
# connection appetite so it can't exhaust the database's connection limit. Tune
# via env if a specific tier needs more/fewer.
client = AsyncIOMotorClient(
    MONGO_URL,
    maxPoolSize=int(os.environ.get("MONGO_MAX_POOL_SIZE", "50")),
    minPoolSize=int(os.environ.get("MONGO_MIN_POOL_SIZE", "0")),
    maxIdleTimeMS=int(os.environ.get("MONGO_MAX_IDLE_MS", "60000")),
    # Explicit timeouts (Phase 21): a stalled database fails a request fast instead of hanging a worker.
    serverSelectionTimeoutMS=int(os.environ.get("MONGO_SELECT_TIMEOUT_MS", "5000")),
    connectTimeoutMS=int(os.environ.get("MONGO_CONNECT_TIMEOUT_MS", "5000")),
    socketTimeoutMS=int(os.environ.get("MONGO_SOCKET_TIMEOUT_MS", "30000")),
    waitQueueTimeoutMS=int(os.environ.get("MONGO_WAIT_QUEUE_TIMEOUT_MS", "10000")),
)
db = client[DB_NAME]
