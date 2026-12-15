"""Phase 10 Part 2 checks: vehicle phone drawer behaviour + JRN-94..97 (Manage / People per viewer).
Needs seed_info.py plant. Run: PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/part2_checks.py"""
import asyncio
import sys
from playwright.async_api import async_playwright
sys.path.insert(0, "/app/scripts/info_review")
from shell_checks import ctx_for, visible, gone, check, res, errors, VEH, ROUTE, UP, BASE  # noqa: E402

BEETLE, OTHER = "tscheck-veh-beetle", "tscheck-other@example.com"


async def swipe_down(ctx, page, testid):
    await page.wait_for_timeout(800)
    box = await page.locator(f'[data-testid="{testid}"]').bounding_box()
    cdp = await ctx.new_cdp_session(page)
    y0 = box["y"] + 10
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": y0}]})
    for i in range(1, 16):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": y0 + i * 35}]})
        await page.wait_for_timeout(16)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


async def open_vehicle(page, path=f"/feed?focus={VEH}"):
    await page.goto(f"{BASE}{path}")
    ok = await visible(page, "vehicle-info-overlay", 15000)
    await page.wait_for_timeout(900)
    return ok


async def in_manage(page, manage, tid):
    return await page.locator(f'[data-testid="{manage}"] [data-testid="{tid}"]').count() > 0


async def phone_vehicle(b):
    ctx, page = await ctx_for(b, 390)
    ok = await open_vehicle(page)
    check("phone vehicle opens in the shared Vaul drawer", ok and await page.locator('[data-testid="vehicle-info-overlay"][data-vaul-drawer]').count() == 1)
    check("phone vehicle drawer has its handle", await visible(page, "vehicle-info-handle"))
    bottom_ok = await page.evaluate("""() => { const el = document.elementFromPoint(195, window.innerHeight - 20);
        return !!el && !!el.closest('[data-testid="vehicle-info-overlay"]'); }""")
    check("phone vehicle drawer above the tab bar", bottom_ok)
    await page.go_back()
    check("phone vehicle Back closes", await gone(page, "vehicle-info-overlay"))
    await open_vehicle(page)
    await page.mouse.click(195, 20)
    check("phone vehicle backdrop tap closes", await gone(page, "vehicle-info-overlay"))
    await open_vehicle(page)
    await swipe_down(ctx, page, "vehicle-info-overlay")
    check("phone vehicle swipe down closes", await gone(page, "vehicle-info-overlay", 6000))
    # Inner layers close one at a time.
    await open_vehicle(page)
    await page.click('[data-testid="info-image-open"]')
    await page.wait_for_timeout(600)
    popout = await page.locator('[role="dialog"]').count()
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(600)
    check("phone vehicle Escape closes only the image pop-out", popout >= 2 and await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1
          and await page.locator('[role="dialog"]').count() == 1)
    await page.click('[data-testid="info-image-open"]')
    await page.wait_for_timeout(600)
    await page.go_back()
    await page.wait_for_timeout(700)
    check("phone vehicle Back closes only the image pop-out", await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1
          and await page.locator('[role="dialog"]').count() == 1)
    await page.locator('[data-testid="info-report-btn"]').scroll_into_view_if_needed()
    await page.click('[data-testid="info-report-btn"]')
    await visible(page, "report-dialog")
    await page.locator('[data-testid^="report-reason-"]').first.click()
    focus_ok = await page.evaluate("!!document.activeElement.closest('[data-testid=report-dialog]')")
    check("phone vehicle Report dialog keeps keyboard focus", focus_ok)
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(500)
    check("phone vehicle Escape closes only the Report dialog", await page.locator('[data-testid="report-dialog"]').count() == 0
          and await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1)
    await page.keyboard.press("Escape")
    check("phone vehicle Escape then closes the drawer", await gone(page, "vehicle-info-overlay"))
    # comments=1 deep link scrolls to the thread.
    await open_vehicle(page, f"/feed?focus={VEH}&comments=1")
    await page.wait_for_timeout(1200)
    in_view = await page.evaluate("""() => { const r = document.querySelector('[data-testid="info-comments"]').getBoundingClientRect();
        return r.top < window.innerHeight && r.bottom > 0; }""")
    check("phone vehicle comments=1 scrolls to comments", in_view)
    # Vehicle -> its route stacks; Escape / Back return to the vehicle.
    await open_vehicle(page)
    r = page.locator(f'[data-testid="vehicle-route-{ROUTE}"]')
    await r.scroll_into_view_if_needed()
    await r.click()
    check("phone vehicle -> route stacks over the vehicle", await visible(page, "route-drawer")
          and await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1)
    await page.wait_for_timeout(800)
    await page.go_back()
    check("phone Back from route returns to the vehicle", await gone(page, "route-drawer")
          and await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1)
    await ctx.close()
    # Render screen (owner, photo-only vehicle): Escape and Back close only it. No render is started.
    for w in (390, 1440):
        d = "phone" if w < 500 else "desktop"
        ctx, page = await ctx_for(b, w, "member.test@example.com")
        await page.goto(f"{BASE}/garage")
        await page.locator(f'[data-testid="gallery-card-{BEETLE}"]').first.click(timeout=20000)
        await visible(page, "vehicle-info-overlay")
        await page.wait_for_timeout(900)
        await page.click('[data-testid="info-render-open-btn"]')
        check(f"{d} render screen opens over the vehicle", await visible(page, "info-render-sheet"))
        await page.keyboard.press("Escape")
        check(f"{d} Escape closes only the render screen", await gone(page, "info-render-sheet")
              and await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1)
        await page.click('[data-testid="info-render-open-btn"]')
        await visible(page, "info-render-sheet")
        await page.go_back()
        check(f"{d} Back closes only the render screen", await gone(page, "info-render-sheet")
              and await page.locator('[data-testid="vehicle-info-overlay"]').count() == 1)
        await ctx.close()


async def viewers(b):
    for w in (1440, 390):
        d = "desktop" if w > 500 else "phone"
        # JRN-94 owner
        ctx, page = await ctx_for(b, w, "member.test@example.com")
        await page.goto(f"{BASE}/garage")
        await page.locator(f'[data-testid="gallery-card-{VEH}"]').first.click(timeout=20000)
        await visible(page, "vehicle-info-overlay")
        await page.wait_for_timeout(900)
        ok = all([await in_manage(page, "info-controls", t) for t in ("info-visibility-section", "info-owned-toggle", "info-delete-btn")])
        check(f"{d} JRN-94 vehicle owner: visibility, owned, Delete in Manage; notes + traits shown",
              ok and await page.locator('[data-testid="info-notes-input"]').count() == 1 and await page.locator('[data-testid="info-traits"]').count() == 1)
        await page.goto(f"{BASE}/routes/{ROUTE}")
        await visible(page, "route-delete-btn", 15000)
        ok = await in_manage(page, "route-controls", "route-delete-btn") and await page.locator('[data-testid="route-controls"] [data-testid^="route-visibility"]').count() > 0
        check(f"{d} JRN-94 route owner: visibility + Delete in Manage; vibes + notes editable",
              ok and await page.locator('[data-testid="route-notes-input"]').count() == 1 and await page.locator('[data-testid="route-vibes-section"]').count() == 1)
        await page.goto(f"{BASE}/events/{UP}")
        await visible(page, "event-detail-edit", 15000)
        ok = all([await in_manage(page, "event-detail-manage", t) for t in ("event-detail-edit", "event-detail-delete")])
        check(f"{d} JRN-94 event host: Edit + Delete in Manage", ok)
        await ctx.close()
        # JRN-95 other member / JRN-96 admin
        for who, label in ((OTHER, "JRN-95 member"), ("admin.test@example.com", "JRN-96 admin")):
            ctx, page = await ctx_for(b, w, who)
            admin = "admin" in who
            await open_vehicle(page)
            v = await page.locator('[data-testid="info-people"]').inner_text()
            ok = "SPOTTED BY" in v.upper() and await in_manage(page, "info-controls", "info-report-btn") \
                and (await in_manage(page, "info-controls", "info-delete-btn")) == admin \
                and await page.locator('[data-testid="info-owned-toggle"], [data-testid="info-notes-input"]').count() == 0
            check(f"{d} {label} vehicle: Spotted by, Report{' + Delete (admin)' if admin else ''}, no owner tools", ok)
            await page.goto(f"{BASE}/routes/{ROUTE}")
            await visible(page, "route-detail-distance", 15000)
            v = await page.locator('[data-testid="info-people"]').inner_text()
            ok = "DRIVEN BY" in v.upper() and await in_manage(page, "route-manage", "route-report-btn") \
                and (await in_manage(page, "route-manage", "route-admin-delete-btn")) == admin \
                and await page.locator('[data-testid="route-controls"], [data-testid="route-notes-input"]').count() == 0
            check(f"{d} {label} route: Driven by, Report{' + Delete (admin)' if admin else ''}, no owner tools", ok)
            await page.goto(f"{BASE}/events/{UP}")
            await visible(page, "event-detail-report", 15000)
            v = await page.locator('[data-testid="info-people"]').inner_text()
            ok = "HOSTED BY" in v.upper() and await in_manage(page, "event-detail-manage", "event-detail-report") \
                and (await in_manage(page, "event-detail-manage", "event-detail-admin-delete")) == admin \
                and await page.locator('[data-testid="event-detail-edit"]').count() == 0
            check(f"{d} {label} event: Hosted by, Report{' + Delete (admin)' if admin else ''}, no Edit", ok)
            await ctx.close()
        # JRN-97 guest
        ctx = await b.new_context(viewport={"width": w, "height": 900 if w > 500 else 844}, has_touch=w < 500, is_mobile=w < 500)
        await ctx.route("**/api/admin/integrations-health*", lambda r: r.abort())
        page = await ctx.new_page()
        page.on("pageerror", lambda e: errors.append(f"guest {w}: {str(e)[:200]}"))
        await page.goto(f"{BASE}/routes/{ROUTE}")
        ok = await visible(page, "route-detail-nudge", 15000)
        dis = await page.locator('[data-testid="route-navigate-btn"]').is_disabled()
        check(f"{d} JRN-97 guest route: sign-up nudge + locked Navigate", ok and dis)
        await page.goto(f"{BASE}/events/{UP}")
        check(f"{d} JRN-97 guest event opens in the shell", await visible(page, "event-drawer", 15000))
        await ctx.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        await phone_vehicle(b)
        await viewers(b)
        await b.close()
    print(sum(o for _, o in res), "/", len(res), "passed; page/console errors:", len(errors))
    for e in errors:
        print("  ", e)

asyncio.run(main())
