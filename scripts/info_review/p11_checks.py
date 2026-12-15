"""Phase 11 checks: JRN-100..110 at 1440 + 390 (event hearts, Driven in, encyclopedia, event nudge,
event visibility, Report focus return, owner credit, "View on map"). Needs seed_info.py plant.
Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/p11_checks.py"""
import asyncio
import os
import sys
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from playwright.async_api import async_playwright
sys.path.insert(0, "/app/scripts/info_review")
from shell_checks import ctx_for, visible, gone, check, res, errors, VEH, ROUTE, UP, BASE  # noqa: E402

load_dotenv("/app/backend/.env")
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
M, A, O = "member.test@example.com", "admin.test@example.com", "tscheck-other@example.com"


async def wait_text(page, tid, t=8000):
    await page.wait_for_selector(f'[data-testid="{tid}"]', timeout=t)
    return (await page.locator(f'[data-testid="{tid}"]').first.inner_text()).strip()


async def open_route(page):
    await page.goto(f"{BASE}/routes/{ROUTE}")
    await visible(page, "route-detail-distance", 15000)
    await page.wait_for_timeout(900)


async def run(b, w):
    d = "desktop" if w > 500 else "phone"
    member = await db.users.find_one({"email": M})
    # JRN-100 event hearts (other member hearts the host's event)
    ctx, page = await ctx_for(b, w, O)
    await page.goto(f"{BASE}/events/{UP}")
    btn = page.locator('[data-testid="event-react-heart"]')
    await btn.wait_for(timeout=15000)
    before = await btn.inner_text()
    await btn.click(); await page.wait_for_timeout(1200)
    mid = await btn.inner_text()
    n_notes = await db.notifications.count_documents({"user_id": member["user_id"], "type": "reaction", "link": f"/events/{UP}"})
    await btn.click(); await page.wait_for_timeout(1200)
    check(f"{d} JRN-100 heart +1 then back, host notified once", mid != before and await btn.inner_text() == before and n_notes == 1)
    await page.goto(f"{BASE}/feed?view=events")
    check(f"{d} JRN-100 event card shows the heart count", await visible(page, f"event-heart-count-{UP}", 15000))
    # JRN-101 Driven in (other's vehicle → Community view on top; Back → route)
    await open_route(page)
    await page.locator('[data-testid="route-vehicle"]').scroll_into_view_if_needed()
    await page.click('[data-testid="route-vehicle"]')
    ok = await visible(page, "vehicle-info-overlay", 10000) and await page.locator('[data-testid="route-drawer"]').count() == 1
    await page.wait_for_timeout(900)
    ok = ok and await page.locator('[data-testid="info-owned-toggle"]').count() == 0 and await page.locator('[data-testid="info-report-btn"]').count() == 1
    check(f"{d} JRN-101 Driven in opens the vehicle on top (Community view)", ok)
    await page.go_back()
    check(f"{d} JRN-101 Back returns to the route", await gone(page, "vehicle-info-overlay") and await page.locator('[data-testid="route-drawer"]').count() == 1)
    # JRN-103 deleted / private vehicle → not available
    await db.routes.update_one({"id": ROUTE}, {"$set": {"vehicle.id": "tscheck-veh-gone"}})
    await open_route(page)
    await page.locator('[data-testid="route-vehicle"]').scroll_into_view_if_needed()
    await page.click('[data-testid="route-vehicle"]')
    check(f"{d} JRN-103 deleted vehicle shows 'not available'", await visible(page, "route-vehicle-unavailable"))
    await db.routes.update_one({"id": ROUTE}, {"$set": {"vehicle.id": VEH, "vehicle_private": True}})
    await open_route(page)
    check(f"{d} JRN-103 private vehicle shows 'not available'", await visible(page, "route-vehicle-unavailable")
          and await page.locator('[data-testid="route-vehicle"]').count() == 0)
    await db.routes.update_one({"id": ROUTE}, {"$unset": {"vehicle_private": ""}})
    # JRN-108 Report focus returns to the button (vehicle, route, event)
    for path, ready, rb in ((f"/feed?focus={VEH}", "info-title", "info-report-btn"), (f"/routes/{ROUTE}", "route-detail-distance", "route-report-btn"),
                            (f"/events/{UP}", "event-detail-report", "event-detail-report")):
        await page.goto(f"{BASE}{path}")
        await visible(page, ready, 15000)
        await page.wait_for_timeout(900)
        await page.locator(f'[data-testid="{rb}"]').scroll_into_view_if_needed()
        await page.focus(f'[data-testid="{rb}"]')
        await page.keyboard.press("Enter")
        opened = await visible(page, "report-dialog")
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(800)
        back = await page.evaluate("document.activeElement && document.activeElement.getAttribute('data-testid')")
        check(f"{d} JRN-108 {rb}: Escape returns focus to Report", opened and back == rb)
    # JRN-110 route map label
    await open_route(page)
    await page.wait_for_selector('[data-testid="route-detail-driven"]', timeout=15000)
    check(f"{d} JRN-110 route Map button removed (batch 4: the place name opens the map)", await page.locator('[data-testid="route-view-map-btn"]').count() == 0)
    await ctx.close()

    # Owner: JRN-102, JRN-104, JRN-109, JRN-107, own heart blocked
    ctx, page = await ctx_for(b, w, M)
    await open_route(page)
    await page.locator('[data-testid="route-vehicle"]').scroll_into_view_if_needed()
    await page.click('[data-testid="route-vehicle"]')
    ok = await visible(page, "vehicle-info-overlay", 10000)
    await page.wait_for_timeout(900)
    check(f"{d} JRN-102 own Driven in opens Garage view (owner tools)", ok and await page.locator('[data-testid="info-notes-input"]').count() == 1)
    await page.go_back()
    check(f"{d} JRN-102 Back returns to the route", await gone(page, "vehicle-info-overlay") and await page.locator('[data-testid="route-drawer"]').count() == 1)
    await page.goto(f"{BASE}/garage")
    await page.locator(f'[data-testid="gallery-card-{VEH}"]').first.click(timeout=20000)
    await visible(page, "vehicle-info-overlay")
    await page.wait_for_timeout(1500)
    people = await page.locator('[data-testid="info-people"]').inner_text()
    check(f"{d} JRN-109 own vehicle People row: Spotted by + name + hearts",
          "SPOTTED BY" in people.upper() and (member.get("name") or "") in people and await page.locator('[data-testid="info-react-heart"]').count() == 1)
    enc = page.locator('[data-testid="info-encyclopedia-btn"]')
    has = await enc.count() == 1
    if has:
        await enc.click()
        await page.wait_for_url("**/encyclopedia/**", timeout=10000)
    check(f"{d} JRN-104 Garage vehicle shows Encyclopedia entry and opens it", has and "/encyclopedia/" in page.url)
    await page.goto(f"{BASE}/events/{UP}")
    await visible(page, "event-manage-visibility", 15000)
    own_heart_disabled = await page.locator('[data-testid="event-react-heart"]').is_disabled()
    check(f"{d} JRN-100 host can't heart own event", own_heart_disabled)
    await page.locator('[data-testid="event-manage-visibility-private"]').scroll_into_view_if_needed()
    await page.click('[data-testid="event-manage-visibility-private"]')
    await page.wait_for_timeout(1500)
    saved = (await db.events.find_one({"id": UP}))["visibility"] == "private"
    await ctx.close()
    ctx, page = await ctx_for(b, w, O)
    await page.goto(f"{BASE}/feed?view=events")
    await page.wait_for_timeout(3000)
    hidden_in_list = await page.locator(f'[data-testid="event-card-{UP}"]').count() == 0
    await page.goto(f"{BASE}/events/{UP}")
    link_ok = await visible(page, "event-detail-report", 15000)
    check(f"{d} JRN-107 host visibility saves at once; others follow it (not listed, link works)", saved and hidden_in_list and link_ok)
    await db.events.update_one({"id": UP}, {"$set": {"visibility": "public"}})
    # JRN-105 encyclopedia community list
    await page.goto(f"{BASE}/encyclopedia/model/porsche%7C911")
    tile = page.locator(f'[data-testid="encyclopedia-community-vehicle-{VEH}"]')
    ok = await visible(page, f"encyclopedia-community-vehicle-{VEH}", 15000)
    href = await page.locator('[data-testid="encyclopedia-model-community"]').get_attribute("href")
    await tile.click()
    ok = ok and await visible(page, "vehicle-info-overlay", 10000)
    await page.wait_for_timeout(900)
    await page.go_back()
    ok = ok and await gone(page, "vehicle-info-overlay") and "/encyclopedia/" in page.url
    check(f"{d} JRN-105 'Spotted in the community' lists it, opens in the shell, See all → feed", ok and href.startswith("/feed?q="))
    await ctx.close()
    # JRN-106 signed-out event nudge
    gctx = await b.new_context(viewport={"width": w, "height": 900 if w > 500 else 844}, has_touch=w < 500, is_mobile=w < 500)
    await gctx.route("**/api/admin/integrations-health*", lambda r: r.abort())
    g = await gctx.new_page()
    g.on("pageerror", lambda e: errors.append(f"guest {w}: {str(e)[:200]}"))
    await g.goto(f"{BASE}/events/{UP}")
    check(f"{d} JRN-106 signed-out event shows the sign-up nudge", await visible(g, "event-detail-nudge", 15000))
    await gctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            await run(b, w)
        await b.close()
    print(sum(o for _, o in res), "/", len(res), "passed; page/console errors:", len(errors))
    for e in errors:
        print("  ", e)

asyncio.run(main())
