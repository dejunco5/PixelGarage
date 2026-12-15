"""Phase 13 card + encyclopedia content inventory (Q-26, JRN-134). Seed: seed_info.py plant && p13_seed.py plant.
  PLAYWRIGHT_BROWSERS_PATH=/pw-browsers /root/pwenv/bin/python scripts/info_review/card_inventory.py before|after|diff
Writes test_reports/phase13/cards_<label>.json; diff writes cards_diff.md."""
import asyncio, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from inventory import BASE, COLLECT, M, A, login, norm  # noqa: E402

OUT = "/app/test_reports/phase13"
ENC_911 = "porsche%7C911%7C1974-1989%7Cg-model%7Ccarrera%7C"
# (name, viewer, path, [card testids]  or  None = whole page <main>)
VARIANTS = [
    ("garage_vehicles", M, "/garage", ["gallery-card-tscheck-veh-911", "gallery-card-tscheck-veh-beetle",
                                        "gallery-card-tscheck-veh-bare", "gallery-card-tscheck-veh-owned"]),
    ("feed_vehicles", A, "/feed?view=feed", ["feed-card-tscheck-veh-911", "feed-card-tscheck-veh-beetle", "feed-card-tscheck-veh-bare"]),
    ("feed_vehicles_guest", None, "/feed?view=feed", ["feed-card-tscheck-veh-911"]),
    ("garage_routes", M, "/garage?tab=routes", ["route-card-tscheck-route-ggp"]),
    ("feed_routes", A, "/feed?tab=routes", ["route-card-tscheck-route-ggp"]),
    ("garage_events", M, "/garage?tab=events", ["event-card-evt_tscheckupcoming", "event-card-evt_tscheckpast",
                                                 "event-card-evt_tscheclive", "event-card-evt_tscheckpriv"]),
    ("feed_events_guest", None, "/feed?view=events", ["event-card-evt_tscheckupcoming", "event-card-evt_tscheclive"]),
    ("discover_top_events", A, "/feed?view=discover", ["top-events-row"]),
    ("encyclopedia_list", None, "/feed?view=encyclopedia", ["encyclopedia-card-porsche|911", "encyclopedia-card-datsun|240z|1970-1973|s30||",
                                                            "encyclopedia-card-hot wheels|bone shaker||||toy"]),
    ("encyclopedia_entry", M, f"/encyclopedia/{ENC_911}", None),
    ("encyclopedia_entry_guest", None, f"/encyclopedia/{ENC_911}", None),
    ("encyclopedia_model", M, "/encyclopedia/model/porsche%7C911", None),
    ("encyclopedia_toy", None, "/encyclopedia/hot%20wheels%7Cbone%20shaker%7C%7C%7C%7Ctoy", None),
]


async def run(label):
    from playwright.async_api import async_playwright
    os.makedirs(OUT, exist_ok=True)
    result = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in (1440, 390):
            for name, who, path, cards in VARIANTS:
                ctx, page = await login(b, w, who)
                await page.goto(f"{BASE}{path}")
                try:
                    await page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:
                    pass
                await page.wait_for_timeout(2500)
                for sel in (cards or ["__main__"]):
                    root = ["main"] if sel == "__main__" else [f'[data-testid="{sel}"]']
                    if sel != "__main__":
                        try:
                            await page.locator(root[0]).first.scroll_into_view_if_needed(timeout=8000)
                        except Exception:
                            pass
                    else:
                        await page.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { scrollTo(0, y); await new Promise(r => setTimeout(r, 80)); } }")
                        await page.wait_for_timeout(1500)
                    data = await page.evaluate(COLLECT, root)
                    key = f"{name}:{sel}@{w}"
                    result[key] = {"root": data["root"], "testids": sorted({norm(t) for t in data["testids"]}),
                                   "texts": sorted({norm(t) for t in data["texts"]})}
                    print(label, key, data["root"], len(data["testids"]), len(data["texts"]))
                await ctx.close()
        await b.close()
    json.dump(result, open(f"{OUT}/cards_{label}.json", "w"), indent=1)


SEP = " · "


def clean_text(t):
    """Separators aren't content: drop leading/trailing "·" and pure-separator strings."""
    return t.strip().strip("·").strip()


def diff(name):
    """name = "cards" (this script) or "inventory" (inventory.py info pages, same OUT dir)."""
    b, a = json.load(open(f"{OUT}/{name}_before.json")), json.load(open(f"{OUT}/{name}_after.json"))
    lines, total, splits = [f"# {name} inventory diff (before → after)\n"], 0, []
    for k in b:
        if b[k]["root"] is None:
            lines.append(f"\n## {k}\nnot found BEFORE (skipped)\n")
            continue
        after = a.get(k, {"testids": [], "texts": []})
        a_txt = {clean_text(norm(t)) for t in after["texts"]} - {""}
        b_txt = {clean_text(norm(t)) for t in b[k]["texts"]} - {""}
        miss_ids = sorted(set(b[k]["testids"]) - set(after["testids"]))
        miss_txt = []
        for t in sorted(b_txt - a_txt):
            parts = [clean_text(x) for x in t.split(SEP) if clean_text(x)]
            if len(parts) > 1 and all(x in a_txt for x in parts):
                splits.append((k, t, parts))
            else:
                miss_txt.append(t)
        total += len(miss_ids) + len(miss_txt)
        added = sorted(a_txt - b_txt)
        lines.append(f"\n## {k}\nmissing testids: {miss_ids or 'none'}\nmissing texts: {miss_txt or 'none'}\nnew texts: {added or 'none'}\n")
    lines.insert(1, f"\n**Total missing: {total}**\n\nCounted as kept because the string was split into parts that are all still present ({len(splits)}):\n"
                 + "".join(f"- `{k}`: \"{t}\" → {parts}\n" for k, t, parts in splits))
    open(f"{OUT}/{name}_diff.md", "w").write("".join(lines))
    print(name, "total missing", total, "splits", len(splits))


if __name__ == "__main__":
    diff(sys.argv[2] if len(sys.argv) > 2 else "cards") if sys.argv[1] == "diff" else asyncio.run(run(sys.argv[1]))
