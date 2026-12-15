"""Phase 12 quick browser checks (JRN-112..120) at 1440 + 390. Seeds tscheck data directly in Mongo and
removes it at the end. No AI calls: recaps are saved with photos only (a note would be moderated).
Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p12_checks.py"""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from playwright.async_api import async_playwright
sys.path.insert(0, "/app/scripts/info_review")
from shell_checks import ctx_for, visible, gone, check, res, errors, BASE  # noqa: E402

load_dotenv("/app/backend/.env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
M, A = "member.test@example.com", "admin.test@example.com"
NOW = datetime.now(timezone.utc)
T = {"tscheck": True}


def ev(i, days, **extra):
    return {**T, "id": f"evt_tscheckp12{i}", "creator_name": "Member", "title": f"P12 meet {i}", "type": "meet", "status": "active",
            "visibility": "public", "event_tz": "UTC", "start_at": (NOW + timedelta(days=days)).isoformat(),
            "end_at": (NOW + timedelta(days=days, hours=2)).isoformat(), "location": {"name": "Lot", "lat": 37.77, "lng": -122.45},
            "created_at": NOW.isoformat(), **extra}


def entry(make, model, body, vtype="Car", ys=1990, ye=1997):
    mmk = f"{make}|{model}".lower()
    return {**T, "key": f"{mmk}|{ys}-{ye}|||", "make": make, "model": model, "make_model_key": mmk, "body_style": body,
            "vehicle_type": vtype, "year_start": ys, "year_end": ye, "year_range": f"{ys}-{ye}", "summary": "Test entry.",
            "specs": [], "fun_facts": [], "created_at": NOW.isoformat()}


async def seed():
    m = await db.users.find_one({"email": M}); a = await db.users.find_one({"email": A})
    plan = [(1, 3, 2), (2, 2, 5), (3, 10, 3), (4, 5, 3), (5, 20, 1)]
    evs = [ev(i, d) for i, d, _ in plan] + [ev(6, 45), ev(7, 4, visibility="private"), ev("past", -2, photo_count=3)]
    for e in evs:
        e["creator_id"] = m["user_id"]
    await db.events.insert_many(evs)
    hearts = {1: 2, 2: 5, 3: 3, 4: 3, 5: 1, 6: 9, 7: 9}
    await db.reactions.insert_many([{**T, "target_type": "event", "target_id": f"evt_tscheckp12{i}", "user_id": f"tscheck-fan-{i}-{k}",
                                     "reaction": "heart", "created_at": NOW.isoformat()} for i, n in hearts.items() for k in range(n)])
    img = f"{BASE}/icon-512.png"  # any real image; seeded photos never touch storage
    await db.event_photos.insert_many([{**T, "id": f"tscheck-p12ph{k}", "event_id": "evt_tscheckp12past", "user_id": a["user_id"],
                                        "image": img, "heart_count": k, "created_at": NOW.isoformat()} for k in range(3)])
    await db.event_interest.insert_one({**T, "event_id": "evt_tscheckp12past", "user_id": a["user_id"]})
    await db.vehicle_info.insert_many([entry("Tscheckmk", "Alpha", "coupe"), entry("Tscheckot", "Beta", "coupe"),
                                       entry("Tscheckmk", "Gamma", "sedan", ys=2010, ye=2015),
                                       entry("Tscheckun", "Delta", "boat", vtype="Boat", ys=1950, ye=1960), entry("Tscheckns", "Eps", "")])
    return a


async def clean():
    for c in ("events", "reactions", "event_photos", "event_interest", "vehicle_info"):
        await db[c].delete_many({"tscheck": True})
    await db.notifications.delete_many({"link": "/events/evt_tscheckp12past"})
    await db.notification_log.delete_many({"dedupe_key": {"$regex": "evt_tscheckp12"}})  # the per-event dedupe ledger


async def order(page, prefix, ids):
    found = await page.evaluate("(p) => [...document.querySelectorAll(`[data-testid^='${p}']`)].map(e => e.getAttribute('data-testid'))", prefix)
    return [f for f in found if any(f == prefix + i for i in ids)]


async def run(b, w, admin):
    d = "desktop" if w > 500 else "phone"
    top = ["evt_tscheckp122", "evt_tscheckp124", "evt_tscheckp123", "evt_tscheckp121", "evt_tscheckp125"]
    ctx, page = await ctx_for(b, w, A)
    await page.goto(f"{BASE}/feed?view=discover")
    ok = await visible(page, "top-events-row", 15000)
    got = await order(page, "top-event-", top + ["evt_tscheckp126", "evt_tscheckp127"])
    check(f"{d} JRN-112 top events: top 5 by hearts (ties sooner), no far/private", ok and got == ["top-event-" + i for i in top])
    await page.click(f'[data-testid="top-event-{top[0]}"]')
    check(f"{d} JRN-112 tapping a top event opens the shell", await visible(page, "event-drawer"))
    await page.keyboard.press("Escape") if w > 500 else await page.go_back()
    await page.goto(f"{BASE}/feed?view=events")
    await page.click('[data-testid="feed-events-filter-sort-trigger"]')
    await page.click('[data-testid="feed-events-filter-sort-sort-hearted"]')
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(2500)
    got = await order(page, "event-card-", ["evt_tscheckp126"] + top)
    check(f"{d} JRN-113 Most hearted sort orders by hearts then start", got == ["event-card-" + i for i in ["evt_tscheckp126"] + top])
    # JRN-114/115 similar vehicles
    await page.goto(f"{BASE}/encyclopedia/{'tscheckmk%7Calpha%7C1990-1997%7C%7C%7C'}")
    ok = await visible(page, "encyclopedia-similar-section", 15000)
    got = await order(page, "encyclopedia-similar-", ["tscheckot|beta", "tscheckns|eps", "tscheckmk|gamma", "tscheckun|delta"])
    check(f"{d} JRN-114 similar: coupe same era, then type/years, then same make; unrelated absent",
          ok and got == ["encyclopedia-similar-tscheckot|beta", "encyclopedia-similar-tscheckns|eps", "encyclopedia-similar-tscheckmk|gamma"])
    await page.click('[data-testid="encyclopedia-similar-tscheckot|beta"]')
    await page.wait_for_url("**/encyclopedia/tscheckot*", timeout=10000)
    check(f"{d} JRN-114 tap opens that entry", "tscheckot" in page.url)
    await page.goto(f"{BASE}/encyclopedia/{'tscheckns%7Ceps%7C1990-1997%7C%7C%7C'}")
    await visible(page, "encyclopedia-similar-section", 15000)
    got = set(await order(page, "encyclopedia-similar-", ["tscheckmk|alpha", "tscheckot|beta", "tscheckmk|gamma", "tscheckun|delta"]))
    check(f"{d} JRN-115 no body style: falls back to type/years/make", got == {"encyclopedia-similar-tscheckmk|alpha", "encyclopedia-similar-tscheckot|beta", "encyclopedia-similar-tscheckmk|gamma"})
    # JRN-119 non-host: no Add recap
    await page.goto(f"{BASE}/events/evt_tscheckp12past")
    await visible(page, "event-detail-report", 15000)
    check(f"{d} JRN-119 non-host sees no Add recap", await page.locator('[data-testid="event-recap-btn"]').count() == 0)
    await ctx.close()

    ctx, page = await ctx_for(b, w, M)
    await page.goto(f"{BASE}/events/evt_tscheckp121")
    await visible(page, "event-detail-edit", 15000)
    check(f"{d} JRN-119 upcoming event: no Add recap", await page.locator('[data-testid="event-recap-btn"]').count() == 0)
    await page.goto(f"{BASE}/events/evt_tscheckp12past")
    await visible(page, "event-recap-btn", 15000)
    await page.click('[data-testid="event-recap-btn"]')
    await visible(page, "event-recap-photo-tscheck-p12ph0")
    for k in (0, 1):
        await page.click(f'[data-testid="event-recap-photo-tscheck-p12ph{k}"]')
    await page.click('[data-testid="event-recap-save"]')
    ok = await visible(page, "event-host-recap", 10000)
    n = await db.notifications.count_documents({"user_id": admin["user_id"], "link": "/events/evt_tscheckp12past", "title": {"$regex": "^Recap"}})
    photos = await page.locator('[data-testid^="event-host-recap-photo-"]').count()
    check(f"{d} JRN-117 recap (2 photos) shows on the info page; interested member notified once", ok and photos == 2 and n == 1)
    # Edit (pick a third photo) → no new notification
    await page.click('[data-testid="event-recap-btn"]')
    await page.click('[data-testid="event-recap-photo-tscheck-p12ph2"]')
    await page.click('[data-testid="event-recap-save"]')
    await page.wait_for_timeout(1200)
    n = await db.notifications.count_documents({"user_id": admin["user_id"], "link": "/events/evt_tscheckp12past", "title": {"$regex": "^Recap"}})
    check(f"{d} JRN-118 edit updates without a new notification", await page.locator('[data-testid^="event-host-recap-photo-"]').count() == 3 and n == 1)
    # JRN-120 deleted photo drops out
    await db.event_photos.update_one({"id": "tscheck-p12ph2"}, {"$set": {"event_id": "evt_tscheck-parked"}})
    await page.goto(f"{BASE}/events/evt_tscheckp12past")  # direct link (reload would only reload the list behind)
    await visible(page, "event-host-recap", 15000)
    check(f"{d} JRN-120 a deleted recap photo drops out", await page.locator('[data-testid^="event-host-recap-photo-"]').count() == 2)
    await db.event_photos.update_one({"id": "tscheck-p12ph2"}, {"$set": {"event_id": "evt_tscheckp12past"}})
    await page.click('[data-testid="event-recap-btn"]')
    await page.click('[data-testid="event-recap-remove"]')
    check(f"{d} JRN-118 remove restores the automatic recap", await gone(page, "event-host-recap"))
    await ctx.close()


async def main():
    await clean()
    admin = await seed()
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for w in (1440, 390):
                await run(b, w, admin)
            await b.close()
    finally:
        await clean()
    print(sum(o for _, o in res), "/", len(res), "passed; page/console errors:", len(errors))
    for e in errors:
        print("  ", e)

asyncio.run(main())
