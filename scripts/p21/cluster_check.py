"""Phase 21 cluster check (demo data, 390 + 1440): drill from world view to street level by tapping the biggest
cluster each time, then zoom back out step by step. At every step the newest /map/view answer and the markers on
screen are checked:
  - no item twice (a pin id is never repeated, and pins + cluster counts add up to every item in that answer)
  - no cluster of 1
  - the markers on screen are exactly that answer (no stale pins from the previous viewport)
  - after a cluster tap, every member of that cluster is in the new view (as pins or smaller clusters)
  - world zoom at 1440, panned east across the antimeridian: every item drawn once, none in an off-screen world copy
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/p21/cluster_check.py"""
import asyncio, json, re
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
LOGIN = re.search(r'page\.evaluate\("""(async \(\) => fetch\(\'/api/auth/login\'.*?)"""\)', open("/app/scripts/info_review/p16_sweep.py").read()).group(1)
OUT = "/app/test_reports/phase21/clusters"


def inside(b, p):
    s, w, n, e = b
    return s - 1e-9 <= p["lat"] <= n + 1e-9 and w - 1e-9 <= p["lng"] <= e + 1e-9


async def run(p, width, fails):
    b = await p.chromium.launch()
    page = await (await b.new_context(viewport={"width": width, "height": 900 if width > 500 else 844})).new_page()
    answers = []

    async def on_response(r):
        if "/api/map/view" in r.url and r.status == 200:
            answers.append(await r.json())
    page.on("response", on_response)
    await page.goto(BASE + "/login")
    await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-consent','accepted'); localStorage.setItem('pg-welcome-seen','1')")
    await page.evaluate(LOGIN)
    await page.goto(BASE + "/map")
    await page.wait_for_selector(".map-cluster, .map-pt", timeout=30000)

    async def settle():
        n = len(answers)
        for _ in range(30):
            await page.wait_for_timeout(150)
            if len(answers) > n:
                break
        await page.wait_for_timeout(700)

    async def check(tag):
        v = answers[-1]
        ids = [(k, x["id"]) for k, xs in v["pins"].items() for x in xs]
        if len(ids) != len(set(ids)):
            fails.append(f"{tag}: a pin appears twice")
        if any(c["count"] < 2 for c in v["clusters"]):
            fails.append(f"{tag}: cluster of 1")
        dom_clusters = sorted(int(x) for x in await page.locator(".map-cluster").evaluate_all("els => els.map(e => e.dataset.count)"))
        if dom_clusters != sorted(c["count"] for c in v["clusters"]):
            fails.append(f"{tag}: clusters on screen {dom_clusters} != answer {sorted(c['count'] for c in v['clusters'])}")
        dom_pins = await page.locator(".leaflet-marker-icon:not(:has(.map-cluster))").count()
        if dom_pins != len(ids):  # "me" marker is never shown here (Near me not used)
            fails.append(f"{tag}: {dom_pins} pins on screen != {len(ids)} in answer")
        return v

    tag0 = f"{width}"
    await settle()
    for _ in range(3):  # out to the world view
        await page.click(".leaflet-control-zoom-out")
        await settle()
    v = await check(f"{tag0} world z{answers[-1]['zoom']}")
    await page.screenshot(path=f"{OUT}/{width}_z{v['zoom']}_world.jpg", type="jpeg", quality=45)
    step = 0
    while v["clusters"] and step < 18:  # world (z1) to street level (z17) one split at a time
        step += 1
        big = max(range(len(v["clusters"])), key=lambda i: v["clusters"][i]["count"])
        c = v["clusters"][big]
        loc = page.locator(f'.map-cluster[data-count="{c["count"]}"]').first
        await loc.evaluate("e => e.click()")
        await settle()
        nv = await check(f"{tag0} tap{step}")
        got = sum(1 for xs in nv["pins"].values() for x in xs if inside(c["bounds"], x))
        got += sum(k["count"] for k in nv["clusters"] if inside(c["bounds"], k))
        if got < c["count"]:
            fails.append(f"{tag0} tap{step}: cluster of {c['count']} shows only {got} members after the tap")
        if not nv["clusters"]:  # street level: the last cluster's members are all on screen, none hidden under another
            rects = await page.locator(".leaflet-marker-icon:not(:has(.map-cluster))").evaluate_all(
                "els => { const m = document.querySelector('.leaflet-container').getBoundingClientRect();"
                " return els.map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2,"
                " r.x >= m.x && r.right <= m.right && r.y >= m.y && r.bottom <= m.bottom]; }); }")
            on = [r for r in rects if r[2]]
            centres = {(round(x), round(y)) for x, y, _ in on}
            if len(on) < c["count"] or len(centres) < len(on):
                fails.append(f"{tag0} tap{step}: {len(on)} pins on screen ({len(centres)} distinct spots) for a cluster of {c['count']}")
        print(f"{width} tap {step}: z{v['zoom']} -> z{nv['zoom']} cluster {c['count']} {c['kinds']} -> members in view {got}, "
              f"now {sum(len(x) for x in nv['pins'].values())} pins / {len(nv['clusters'])} clusters")
        await page.screenshot(path=f"{OUT}/{width}_tap{step}_z{nv['zoom']}.jpg", type="jpeg", quality=45)
        v = nv
    if v["clusters"]:
        fails.append(f"{tag0}: still clustered after {step} taps")
    for _ in range(v["zoom"]):  # back out, one level at a time
        await page.click(".leaflet-control-zoom-out")
        await settle()
        v = await check(f"{tag0} out z{answers[-1]['zoom']}")
        if answers[-1]["zoom"] <= 2:
            break
    await page.screenshot(path=f"{OUT}/{width}_back_out_z{v['zoom']}.jpg", type="jpeg", quality=45)
    await b.close()


async def world_wrap(p, fails):
    """World zoom at 1440 (the map spans more than 360°), panned east across the antimeridian: every item in the
    answer is drawn once, on screen (none left in an off-screen world copy)."""
    b = await p.chromium.launch()
    page = await (await b.new_context(viewport={"width": 1440, "height": 900})).new_page()
    answers = []

    async def on_response(r):
        if "/api/map/view" in r.url:
            urls.append(f"{r.status} {r.url.split('?')[1][:90]}")
            if r.status == 200:
                answers.append(await r.json())
    urls = []
    page.on("response", on_response)
    await page.goto(BASE + "/login")
    await page.evaluate("localStorage.setItem('pg-demo-tour-seen','1'); localStorage.setItem('pg-consent','accepted'); localStorage.setItem('pg-welcome-seen','1')")
    await page.evaluate(LOGIN)
    await page.goto(BASE + "/map")
    await page.wait_for_selector(".leaflet-marker-icon", timeout=30000)
    await page.wait_for_timeout(1500)
    await page.focus(".leaflet-container")
    for _ in range(8):  # down to z2: the whole world fits (but not twice), so a wrong world copy shows off screen
        if answers and answers[-1]["zoom"] <= 2:
            break
        await page.keyboard.press("-")
        await page.wait_for_timeout(1200)
    await page.wait_for_timeout(1500)
    for step in range(4):
        z = answers[-1]["zoom"]
        n_items = sum(len(x) for x in answers[-1]["pins"].values()) + len(answers[-1]["clusters"])
        off = await page.evaluate("""() => { const r = document.querySelector('.leaflet-container').getBoundingClientRect();
            return [...document.querySelectorAll('.leaflet-marker-icon')].filter(m => { const b = m.getBoundingClientRect();
            const x = b.left + b.width / 2; return x < r.left || x > r.right; }).length; }""")
        dom = await page.locator(".leaflet-marker-icon").count()
        print(f"world wrap step {step}: z{z} answer {n_items} items, {dom} markers, {off} off screen; last {urls[-1]}")
        if z > 2:
            fails.append(f"world wrap: couldn't reach world zoom (z{z})")
            break
        if off or dom != n_items:
            fails.append(f"world wrap step {step}: {off} markers off screen, {dom} drawn for {n_items} items")
        await page.screenshot(path=f"{OUT}/1440_world_pan{step}.jpg", type="jpeg", quality=45)
        for _ in range(8):  # ~640px east per step: crosses the antimeridian within the loop
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(80)
        await page.wait_for_timeout(2000)
    await b.close()


async def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    fails = []
    async with async_playwright() as p:
        for w in (390, 1440):
            await run(p, w, fails)
        await world_wrap(p, fails)
    print("FAILS:", json.dumps(fails, indent=1) if fails else "none")


asyncio.run(main())
