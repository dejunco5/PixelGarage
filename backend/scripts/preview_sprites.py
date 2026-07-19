"""Preview: regenerate a couple of demo sprites with the new green->cutout->bg
pipeline and render one cutout over all 10 backgrounds. Saves to public."""
import asyncio, os, io, base64, urllib.request
from dotenv import load_dotenv
from PIL import Image
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()
from services.ai import generate_sprite
from services.sprites import BACKGROUNDS, composite_on_background, _decode, green_screen_cutout

OUT = "/app/frontend/public/sprite_previews"
os.makedirs(OUT, exist_ok=True)


def fetch_b64(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return base64.b64encode(urllib.request.urlopen(req, timeout=30).read()).decode()


def save_dataurl(data_url, path):
    b64 = data_url.split(",", 1)[1]
    with open(path, "wb") as f:
        f.write(base64.b64decode(b64))


async def main():
    c = AsyncIOMotorClient(os.environ["MONGO_URL"]); db = c[os.environ["DB_NAME"]]
    demo = await db.users.find_one({"email": "demo@pixelgarage.app"})
    q = {"user_id": demo["user_id"], "sprite_image": {"$ne": None}, "collected": {"$ne": False}}
    picks = ["Porsche", "Ducati", "Volkswagen"]
    cutout_for_grid = None
    for name in picks:
        rec = await db.car_records.find_one({**q, "make": {"$regex": name}})
        if not rec:
            continue
        car = {k: rec.get(k) for k in ("vehicle_type", "make", "model", "year", "color", "livery")}
        b64 = fetch_b64(rec["original_image"])
        res = await generate_sprite(b64, car)
        if not res:
            print(f"{name}: FAILED"); continue
        slug = f"{name.lower()}_{rec['id'][:6]}"
        save_dataurl(res["sprite"], f"{OUT}/{slug}_composited.png")
        save_dataurl(res["sprite_transparent"], f"{OUT}/{slug}_cutout.png")
        print(f"{name}: OK bg={res['sprite_bg']}")
        if cutout_for_grid is None:
            cutout_for_grid = _decode(res["sprite_transparent"])

    # One cutout over all 10 backgrounds -> a labeled grid.
    if cutout_for_grid is not None:
        tile = 320
        cols, rows = 5, 2
        grid = Image.new("RGB", (cols * tile, rows * tile), (30, 30, 30))
        for i, bg in enumerate(BACKGROUNDS):
            data_url, _ = composite_on_background(cutout_for_grid, bg)
            im = _decode(data_url).convert("RGB").resize((tile, tile), Image.LANCZOS)
            grid.paste(im, ((i % cols) * tile, (i // cols) * tile))
        grid.save(f"{OUT}/all_backgrounds_grid.png")
        print("wrote all_backgrounds_grid.png")

asyncio.run(main())
