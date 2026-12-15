import asyncio, io, os, sys
from playwright.async_api import async_playwright
from PIL import Image

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
import sys as _s
OUT = _s.argv[1] if len(_s.argv) > 1 else "/app/test_reports/info_review"
PW = "Velvet-Piston-48z"
MEMBER, ADMIN = "member.test@example.com", "admin.test@example.com"
VEH, BEETLE, ROUTE, UP, PAST = "tscheck-veh-911", "tscheck-veh-beetle", "tscheck-route-ggp", "evt_tscheckupcoming", "evt_tscheckpast"
IGNORE = ("integrations-health", "ERR_FAILED", "ERR_ABORTED")
errors, files = [], []
HIDE = "[data-sonner-toaster]{display:none !important} *{caret-color:transparent !important}"


async def new(b, w, email=None):
    ctx = await b.new_context(viewport={"width": w, "height": 900 if w > 500 else 844},
                              has_touch=w < 500, is_mobile=w < 500)
    await ctx.route("**/api/admin/integrations-health*", lambda r: r.abort())
    page = await ctx.new_page()
    tag = f"{w} {email or 'guest'}"
    page.on("console", lambda m: m.type == "error" and not any(i in m.text for i in IGNORE)
            and errors.append(f"{tag} {page.url.replace(BASE, '')}: {m.text[:220]}"))
    page.on("pageerror", lambda e: errors.append(f"{tag} {page.url.replace(BASE, '')}: PAGEERROR {str(e)[:220]}"))
    if email:
        await page.goto(f"{BASE}/login")
        await page.fill('input[type="email"]', email)
        await page.fill('input[type="password"]', PW)
        await page.click('[data-testid="auth-submit"]')
        await page.wait_for_url(lambda u: "/login" not in u, timeout=20000)
    else:
        await page.goto(f"{BASE}/feed")
    try:
        await page.click('[data-testid="consent-accept"]', timeout=4000)
    except Exception:
        pass
    return ctx, page


async def settle(page, ms=1800):
    try:
        await page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    await page.wait_for_timeout(ms)
    await page.add_style_tag(content=HIDE)


def save(img_bytes_list, name):
    imgs = [Image.open(io.BytesIO(x)).convert("RGB") for x in img_bytes_list]
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs) + 6 * (len(imgs) - 1)
    out = Image.new("RGB", (w, h), (220, 38, 38))
    y = 0
    for i in imgs:
        out.paste(i, (0, y))
        y += i.height + 6
    path = f"{OUT}/{name}.png"
    out.save(path)
    files.append(path)


async def overlay_parts(page, name, max_parts=6, testid="vehicle-info-overlay"):
    ov = page.locator(f'[data-testid="{testid}"]')
    await ov.wait_for(timeout=15000)
    await settle(page, 2500)
    handle = await ov.element_handle()
    sc = await page.evaluate_handle("""(root) => {
        const all = [root, ...root.querySelectorAll('*')];
        let best = root, gap = -1;
        for (const el of all) { const g = el.scrollHeight - el.clientHeight;
          const st = getComputedStyle(el).overflowY;
          if (g > gap && (st === 'auto' || st === 'scroll')) { best = el; gap = g; } }
        return best; }""", handle)
    shots = []
    for k in range(max_parts):
        at_end = await page.evaluate("""([el, k]) => { el.scrollTop = k * el.clientHeight * 0.92;
            return el.scrollTop + el.clientHeight >= el.scrollHeight - 2; }""", [sc, k])
        await page.wait_for_timeout(500)
        shots.append(await page.screenshot())
        if at_end:
            break
    save(shots, name)


async def page_full(page, name):
    await settle(page, 2200)
    for tid in ("route-drawer", "event-drawer"):  # Phase 10: detail links open the info shell
        if await page.locator(f'[data-testid="{tid}"]').count():
            await page.wait_for_timeout(700)
            return await overlay_parts(page, name, 6, tid)
    save([await page.screenshot(full_page=True)], name)


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            # owner
            ctx, page = await new(b, w, MEMBER)
            await page.goto(f"{BASE}/garage"); await settle(page)
            card = page.locator(f'[data-testid="gallery-card-{VEH}"]')
            await card.scroll_into_view_if_needed()
            save([await page.screenshot()], f"card_garage_owner_{w}")
            await card.click(); await overlay_parts(page, f"vehicle_garage_owner_{w}_full")
            await page.keyboard.press("Escape"); await page.wait_for_timeout(600)
            await page.locator(f'[data-testid="gallery-card-{BEETLE}"]').click()
            await overlay_parts(page, f"vehicle_photoonly_owner_{w}_full", 3)
            await page.goto(f"{BASE}/feed"); await settle(page)
            save([await page.screenshot()], f"card_feed_owner_{w}")
            await page.locator(f'[data-testid="feed-card-{VEH}"]').first.click()
            await overlay_parts(page, f"vehicle_community_owner_{w}_full", 3)
            await page.goto(f"{BASE}/feed?view=discover"); await settle(page, 2500)
            save([await page.screenshot(full_page=w < 500)], f"card_spotlight_discover_owner_{w}")
            await page.goto(f"{BASE}/routes"); await settle(page)
            save([await page.screenshot()], f"card_route_owner_{w}")
            await page.goto(f"{BASE}/routes/{ROUTE}"); await page_full(page, f"route_own_owner_{w}_full")
            await page.goto(f"{BASE}/events/{UP}"); await page_full(page, f"event_upcoming_host_{w}_full")
            await ctx.close()
            # other member
            ctx, page = await new(b, w, ADMIN)
            await page.goto(f"{BASE}/feed"); await settle(page)
            await page.locator(f'[data-testid="feed-card-{VEH}"]').first.click()
            await overlay_parts(page, f"vehicle_community_other_{w}_full")
            enc = page.locator('[data-testid="info-encyclopedia-btn"]')
            if await enc.count():
                await enc.first.scroll_into_view_if_needed(); await enc.first.click()
                await page.wait_for_url("**/encyclopedia/**", timeout=10000)
                await page_full(page, f"encyclopedia_entry_other_{w}_full")
            await page.goto(f"{BASE}/routes/{ROUTE}"); await page_full(page, f"route_community_other_{w}_full")
            await page.goto(f"{BASE}/feed?view=events"); await settle(page)
            ec = page.locator(f'[data-testid="event-card-{UP}"]')
            if await ec.count():
                await ec.first.scroll_into_view_if_needed()
            save([await page.screenshot()], f"card_event_other_{w}")
            await page.goto(f"{BASE}/events/{UP}"); await page_full(page, f"event_upcoming_other_{w}_full")
            await page.goto(f"{BASE}/events/{PAST}"); await page_full(page, f"event_past_recap_other_{w}_full")
            await ctx.close()
            # guest
            ctx, page = await new(b, w, None)
            await settle(page)
            fc = page.locator(f'[data-testid="feed-card-{VEH}"]')
            if await fc.count():
                await fc.first.click(); await overlay_parts(page, f"vehicle_guest_feed_{w}_full", 4)
            await page.goto(f"{BASE}/s/tscheckshare911"); await page_full(page, f"vehicle_guest_sharelink_{w}")
            await page.goto(f"{BASE}/routes/{ROUTE}"); await page_full(page, f"route_guest_{w}_full")
            await page.goto(f"{BASE}/events/{UP}"); await page_full(page, f"event_upcoming_guest_{w}_full")
            await ctx.close()
        await b.close()
    print(len(files), "files")
    for f in files:
        print(" ", f.replace(OUT + "/", ""))
    print("console errors:", len(errors))
    for e in errors:
        print("  ", e)

asyncio.run(main())
