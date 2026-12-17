"""Phase 19 idempotent field backfills (safe on preview): heart_count (vehicles/routes/events), make_lc + mm_key
(car_records), routes `start` GeoJSON point. Re-running changes nothing once fields are current.
  cd /app/backend && python3 ../scripts/p19/backfill.py"""
import asyncio, os, sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env", override=False)
from core.db import db  # noqa: E402
from core.migrations import phase19_fields  # noqa: E402


async def main():
    print(await phase19_fields(), "| DB:", os.environ["DB_NAME"])


asyncio.run(main())
