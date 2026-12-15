"""JRN-105 empty state: a temporary entry with no community vehicles shows the friendly empty line (model + detail pages)."""
import asyncio, os, sys
sys.path.insert(0, "/app/scripts/info_review")
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from playwright.async_api import async_playwright
from shell_checks import ctx_for, visible, BASE
load_dotenv("/app/backend/.env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
async def main():
    await db.vehicle_info.insert_one({"tscheck": True, "key": "tscheckmake|nothing|||", "make": "Tscheckmake", "model": "Nothing",
        "make_model_key": "tscheckmake|nothing", "vehicle_type": "Car", "summary": "Test entry.", "specs": [], "fun_facts": [], "year_range": "1990–1995"})
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            ctx, page = await ctx_for(b, w)
            await page.goto(f"{BASE}/encyclopedia/model/tscheckmake%7Cnothing")
            ok1 = await visible(page, "encyclopedia-community-empty", 15000)
            await page.goto(f"{BASE}/encyclopedia/tscheckmake%7Cnothing%7C%7C%7C")
            ok2 = await visible(page, "encyclopedia-community-empty", 15000)
            print(w, "empty state model/detail:", ok1, ok2)
            await page.screenshot(path=f"/app/test_reports/info_unify/phase11/encyclopedia_empty_{w}.jpeg", type="jpeg", quality=40)
            await ctx.close()
        await b.close()
    await db.vehicle_info.delete_many({"make_model_key": "tscheckmake|nothing"})
asyncio.run(main())
