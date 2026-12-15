"""Phase 15 Discover inventory (Q-34) + API request count (Q-36), on the demo data.
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/discover_inventory.py before|after|diff
Writes test_reports/phase15/discover_<label>.json (+ discover_diff.md via card_inventory.diff)."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("INV_OUT", "/app/test_reports/phase15")
import card_inventory  # noqa: E402
import inventory  # noqa: E402
from inventory import BASE, COLLECT, login, norm  # noqa: E402

OUT = "/app/test_reports/phase15"
card_inventory.OUT = OUT
VIEWERS = [("ava", "demo-ava@example.com", "Demo-Piston-48z"), ("guest", None, None)]


async def run(label):
    from playwright.async_api import async_playwright
    os.makedirs(OUT, exist_ok=True)
    result = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            for name, email, pw in VIEWERS:
                if pw:
                    inventory.PW = pw
                ctx, page = await login(b, w, email)
                api = []
                page.on("request", lambda r: api.append(r.url.split("/api/")[1].split("?")[0]) if "/api/" in r.url and r.method == "GET" else None)
                await page.goto(f"{BASE}/feed?view=discover")
                try:
                    await page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
                await page.wait_for_timeout(2500)
                start = len(api)
                await page.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 400) { scrollTo(0, y); await new Promise(r => setTimeout(r, 150)); } }")
                await page.wait_for_timeout(2500)
                data = await page.evaluate(COLLECT, ["main"])
                key = f"discover_{name}@{w}"
                result[key] = {"root": data["root"], "testids": sorted({norm(t) for t in data["testids"]}),
                               "texts": sorted({norm(t) for t in data["texts"]}), "api_total": len(api), "api_after_scroll": len(api) - start,
                               "api": sorted(api)}
                print(label, key, len(data["testids"]), len(data["texts"]), "api", len(api))
                await ctx.close()
        await b.close()
    json.dump(result, open(f"{OUT}/discover_{label}.json", "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "diff":
        card_inventory.diff("discover")
        b, a = (json.load(open(f"{OUT}/discover_{x}.json")) for x in ("before", "after"))
        for k in b:
            print(k, "api before", b[k]["api_total"], "after", a[k]["api_total"])
    else:
        asyncio.run(run(sys.argv[1]))
