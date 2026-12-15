"""Phase 10 Part 1 shell/navigation checks (JRN-90/91/92/93 + JRN-99 subset). Needs seed_info.py plant."""
import asyncio
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
OUT = "/app/test_reports/info_unify"
VEH, ROUTE, UP = "tscheck-veh-911", "tscheck-route-ggp", "evt_tscheckupcoming"
res, errors = [], []


def check(name, ok):
    res.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name)


async def ctx_for(b, w, email="admin.test@example.com"):
    ctx = await b.new_context(viewport={"width": w, "height": 900 if w > 500 else 844}, has_touch=w < 500, is_mobile=w < 500)
    await ctx.route("**/api/admin/integrations-health*", lambda r: r.abort())
    page = await ctx.new_page()
    page.on("pageerror", lambda e: errors.append(f"{w}: {str(e)[:200]}"))
    page.on("console", lambda m: m.type == "error" and "integrations-health" not in m.text and "ERR_" not in m.text
            and errors.append(f"{w} console: {m.text[:200]}"))
    await page.goto(f"{BASE}/login")
    await page.fill('input[type="email"]', email)
    await page.fill('input[type="password"]', "Velvet-Piston-48z")
    await page.click('[data-testid="auth-submit"]')
    await page.wait_for_url(lambda u: "/login" not in u, timeout=20000)
    try:
        await page.click('[data-testid="consent-accept"]', timeout=3000)
    except Exception:
        pass
    return ctx, page


async def visible(page, tid, t=8000):
    try:
        await page.wait_for_selector(f'[data-testid="{tid}"]', state="visible", timeout=t)
        return True
    except Exception:
        return False


async def gone(page, tid, t=5000):
    try:
        await page.wait_for_selector(f'[data-testid="{tid}"]', state="detached", timeout=t)
        return True
    except Exception:
        return False


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            d = "desktop" if w > 500 else "phone"
            ctx, page = await ctx_for(b, w)
            # JRN-92 direct links
            await page.goto(f"{BASE}/routes/{ROUTE}")
            check(f"{d} JRN-92 /routes/:id opens shell", await visible(page, "route-drawer") and await visible(page, "route-detail-distance"))
            check(f"{d} JRN-92 URL is background page", "/routes/" not in page.url)
            await page.screenshot(path=f"{OUT}/jrn92_route_direct_{w}.png")
            await page.go_back()
            check(f"{d} JRN-92 Back closes route shell to background", await gone(page, "route-drawer") and "/login" not in page.url)
            await page.goto(f"{BASE}/events/{UP}")
            check(f"{d} JRN-92 /events/:id opens shell", await visible(page, "event-drawer") and await visible(page, "event-detail-interested"))
            await page.screenshot(path=f"{OUT}/jrn92_event_direct_{w}.png")
            if d == "desktop":
                await page.click('[data-testid="info-shell-close"]')
                check("desktop X closes event shell", await gone(page, "event-drawer"))
            else:
                await page.go_back()
                check("phone Back closes event drawer", await gone(page, "event-drawer"))
            await page.goto(f"{BASE}/feed?focus={VEH}")
            check(f"{d} JRN-92 /feed?focus= opens vehicle", await visible(page, "vehicle-info-overlay", 15000))
            # JRN-93 vehicle -> route -> Back -> vehicle
            r = page.locator(f'[data-testid="vehicle-route-{ROUTE}"]')
            await r.scroll_into_view_if_needed()
            await r.click()
            check(f"{d} JRN-93 route opens over vehicle", await visible(page, "route-drawer"))
            await page.go_back()
            ok = await gone(page, "route-drawer") and await visible(page, "vehicle-info-overlay", 3000)
            check(f"{d} JRN-93 Back returns to the vehicle", ok)
            # JRN-90/91 open from cards
            await page.goto(f"{BASE}/feed?view=events")
            await page.locator(f'[data-testid="event-card-{UP}"]').first.click()
            check(f"{d} JRN-90/91 event card opens shell", await visible(page, "event-drawer"))
            if d == "desktop":
                await page.keyboard.press("Escape")
                check("desktop Escape closes event shell", await gone(page, "event-drawer"))
                await page.locator(f'[data-testid="event-card-{UP}"]').first.click()
                await visible(page, "event-drawer")
                await page.mouse.click(30, 450)
                check("desktop backdrop click closes event shell", await gone(page, "event-drawer"))
            else:
                await page.wait_for_timeout(800)  # let the drawer finish sliding in
                box = await page.locator('[data-testid="event-drawer"]').bounding_box()
                bottom_ok = await page.evaluate("""() => { const el = document.elementFromPoint(195, window.innerHeight - 20);
                    return !!el && !!el.closest('[data-testid="event-drawer"]'); }""")
                check("phone JRN-91 tab bar never covers drawer content", bottom_ok)
                cdp = await ctx.new_cdp_session(page)
                y0 = box["y"] + 10
                await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 195, "y": y0}]})
                for i in range(1, 16):
                    await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 195, "y": y0 + i * 35}]})
                    await page.wait_for_timeout(16)
                await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                ok = await gone(page, "event-drawer", 6000)
                if not ok:
                    st = await page.evaluate("""() => { const d = document.querySelector('[data-testid="event-drawer"]');
                        return d ? [d.getAttribute('data-state'), d.style.transform, d.getBoundingClientRect().y, window.scrollY] : null; }""")
                    print("swipe debug", box, st)
                    await page.screenshot(path=f"{OUT}/debug_swipe.png")
                check("phone JRN-91 swipe down closes drawer", ok)
                await page.locator(f'[data-testid="event-card-{UP}"]').first.click()
                await visible(page, "event-drawer")
                await page.mouse.click(195, 30)
                check("phone JRN-91 backdrop tap closes drawer", await gone(page, "event-drawer"))
            # JRN-99 subset: report dialog layering + interested toggle
            await page.goto(f"{BASE}/events/{UP}")
            await visible(page, "event-drawer")
            await page.click('[data-testid="event-detail-report"]')
            await page.wait_for_timeout(500)
            dialogs = await page.locator('[role="dialog"]').count()
            check(f"{d} JRN-99 report dialog opens over the shell", dialogs >= 2)
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
            check(f"{d} JRN-99 Escape closes only the report dialog", await page.locator('[data-testid="event-drawer"]').count() == 1)
            btn = page.locator('[data-testid="event-detail-interested"]')
            before = await btn.inner_text()
            await btn.click(); await page.wait_for_timeout(1200)
            after = await btn.inner_text()
            await btn.click(); await page.wait_for_timeout(1200)
            check(f"{d} JRN-99 interested toggles and back", before != after and await btn.inner_text() == before)
            await ctx.close()
        await b.close()
    print(sum(o for _, o in res), "/", len(res), "passed; page/console errors:", len(errors))
    for e in errors:
        print("  ", e)

if __name__ == "__main__":
    asyncio.run(main())
