import html
import os
import asyncio
import secrets
import logging
from datetime import datetime, timezone, timedelta
from io import BytesIO
from typing import List

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel
from starlette.responses import Response, HTMLResponse, RedirectResponse
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from core.db import db
from core.deps import current_user
from core.render_pool import get_pool
from core.config import APP_URL

router = APIRouter()

logger = logging.getLogger("share")


async def _run_render(fn, *args):
    """Render in a separate process (bursts use other cores, never blocking the
    event loop). Falls back to a thread if the process pool is unavailable."""
    pool = get_pool()
    if pool is not None:
        try:
            return await asyncio.get_event_loop().run_in_executor(pool, fn, *args)
        except Exception as e:
            logger.warning("render pool failed, thread fallback: %s", e)
    return await asyncio.to_thread(fn, *args)


async def _resolve_share_image(key: str, ttl_sec: int, render, owner_id: str):
    """Return (media_url, png_bytes). Fresh hit -> stored media URL. Otherwise
    re-render, upload under the owner's shares/ prefix (so account deletion
    removes it) and delete the previous render's file. If the store is
    unavailable, fall back to inline PNG bytes so shares never break."""
    from services.storage import store_bytes, delete_values
    now = datetime.now(timezone.utc)
    prev = await db.render_cache.find_one({"key": key})
    if prev:
        exp = prev.get("expires_at") or prev.get("purge_at")
        if exp and exp.replace(tzinfo=exp.tzinfo or timezone.utc) > now:
            if prev.get("media_url"):
                return prev["media_url"], None
            if prev.get("png"):
                return None, bytes(prev["png"])
    png = await render()
    if not png:
        return None, None
    media_url = None
    try:
        media_url = await store_bytes(f"shares/{owner_id}", png, "image/png")
    except Exception as e:
        logger.warning("share image upload failed (%s), serving inline: %s", key, e)
    expires = now + timedelta(seconds=ttl_sec)
    doc = {"key": key, "user_id": owner_id, "created_at": now, "expires_at": expires}
    unset = {}
    if media_url:
        # Stored renders keep their row (no TTL) so the file can always be found and deleted.
        doc["media_url"] = media_url
        unset = {"purge_at": "", "png": ""}
    else:
        doc["png"] = png
        doc["purge_at"] = expires
        unset = {"media_url": ""}
    try:
        await db.render_cache.update_one({"key": key}, {"$set": doc, **({"$unset": unset} if unset else {})}, upsert=True)
    except Exception as e:
        logger.warning("render cache store failed (%s): %s", key, e)
    if prev and prev.get("media_url") and prev["media_url"] != media_url:
        await delete_values([prev["media_url"]])
    return media_url, (None if media_url else png)


async def purge_share_renders(query: dict):
    """Delete stored share images (and their cache rows) matching `query`."""
    from services.storage import delete_values
    rows = [r async for r in db.render_cache.find(query, {"_id": 0, "key": 1, "media_url": 1})]
    await delete_values([r.get("media_url") for r in rows])
    if rows:
        await db.render_cache.delete_many({"key": {"$in": [r["key"] for r in rows]}})

MAX_COLLAGE = 6


def _shared_src(doc: dict) -> str | None:
    """Which sprite image a share should use (the sprite on its neutral background)."""
    return doc.get("sprite_image")


def _base_url(request: Request) -> str:
    """Absolute external origin for share/OG links. Pinned to the trusted
    APP_URL server config — never derived from the client-influenced
    X-Forwarded-Host/proto headers, so a crafted header can't rewrite share
    links or point OG image URLs at another host."""
    return APP_URL


def _decode_data_url(data_url: str):
    """('image/png', bytes) from a data URL or a stored media URL/path."""
    from services.storage import load_bytes_mime_sync
    try:
        res = load_bytes_mime_sync(data_url)
    except Exception:
        res = None
    if not res:
        raise HTTPException(status_code=404, detail="Sprite unavailable")
    data, mime = res
    return mime, data


@router.post("/garage/{record_id}/share")
async def create_share_link(record_id: str, request: Request,
                            user: dict = Depends(current_user)):
    """Owner-only. Mints (idempotently) a public share id for a record's SPRITE."""
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if not doc.get("sprite_image"):
        raise HTTPException(status_code=400, detail="Only vehicles with artwork can be shared.")

    share_id = doc.get("share_id") or secrets.token_urlsafe(8)
    await db.car_records.update_one(
        {"id": record_id, "user_id": user["user_id"]},
        {"$set": {"share_id": share_id, "shared": True}},
    )

    base = _base_url(request)
    return {
        "share_id": share_id,
        "share_url": f"{base}/api/s/{share_id}",   # OG-rich link (share this)
        "page_url": f"{base}/s/{share_id}",         # direct React page
    }


@router.get("/share/{share_id}")
async def get_shared_sprite(share_id: str):
    """PUBLIC. Sprite-only payload for the share page (never exposes the source photo)."""
    doc = await db.car_records.find_one({"share_id": share_id, "owner_locked": {"$ne": True}, "visibility": {"$ne": "private"}}, {"_id": 0})
    if not doc or not doc.get("sprite_image"):
        raise HTTPException(status_code=404, detail="Shared sprite not found")
    return {
        "share_id": share_id,
        "make": doc.get("make"),
        "model": doc.get("model"),
        "year": doc.get("year"),
        "color": doc.get("color"),
        "body_type": doc.get("body_type"),
        "vehicle_type": doc.get("vehicle_type") or "Car",
        "sprite_image": _shared_src(doc),
        "owner_name": doc.get("user_name"),
    }


@router.get("/s/{share_id}/sprite.png")
async def shared_sprite_image(share_id: str):
    """PUBLIC. Raw sprite bytes for OG/Twitter image previews."""
    doc = await db.car_records.find_one(
        {"share_id": share_id, "owner_locked": {"$ne": True}, "visibility": {"$ne": "private"}}, {"_id": 0, "sprite_image": 1}
    )
    if not doc or not doc.get("sprite_image"):
        raise HTTPException(status_code=404, detail="Shared sprite not found")
    mime, raw = _decode_data_url(_shared_src(doc))
    return Response(content=raw, media_type=mime,
                    headers={"Cache-Control": "public, max-age=86400"})


# ---------------------------------------------------------------------------
# Branded "Polaroid" — the artwork (on its background) in a cozy
# instant-film frame with a caption + Art Garage wordmark. Used everywhere a
# sprite can be shared, and as the OG/Twitter preview image.
# ---------------------------------------------------------------------------

_FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts")
_LOGO_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo-header.png")
POLA_CREAM = (250, 244, 233)
POLA_INK = (54, 46, 40)
POLA_SOFT = (129, 116, 105)
POLA_CORAL = (230, 116, 74)
POLA_PAPER = (234, 226, 213)   # warm backing behind the tilted card
POLA_W, POLA_H = 1140, 1420    # fixed output size (tilted instant-film on paper)
_POLA_TILT = -3.2              # subtle Polaroid lean


def _brand_font(size: int, weight: int = 600):
    f = ImageFont.truetype(os.path.join(_FONT_DIR, "Fredoka.ttf"), size)
    try:
        # Fredoka variable-font axes are ordered [Weight, Width]; keep Width at
        # its normal 100 so the wordmark matches the header (Fredoka bold 700).
        f.set_variation_by_axes([weight, 100])
    except Exception:
        pass
    return f


def _pixel_font(size: int):
    return ImageFont.truetype(os.path.join(_FONT_DIR, "VT323-Regular.ttf"), size)


def _rounded(im: "Image.Image", radius: int) -> "Image.Image":
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1],
                                           radius=radius, fill=255)
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def _apply_sprite_vignette(photo: "Image.Image") -> "Image.Image":
    """Bake the same soft radial vignette used by the in-app sprite frames onto the
    neutral-grey sprite so the share snap matches (CSS: radial-gradient(120% 100%
    at 50% 42%, transparent 56%, rgba(18,16,28,.18) 100%) + a faint inner ring)."""
    import numpy as np
    rgb = photo.convert("RGB")
    w, h = rgb.size
    arr = np.asarray(rgb).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = 0.5 * w, 0.42 * h
    rx, ry = 1.20 * w, 1.00 * h
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    a = np.clip((d - 0.56) / (1.0 - 0.56), 0.0, 1.0) * 0.18
    a = a[..., None]
    tint = np.array([18.0, 16.0, 28.0], dtype=np.float32)
    out = arr * (1.0 - a) + tint * a
    result = Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGB")
    # faint 1px inner ring (matches the CSS inset white highlight)
    dd = ImageDraw.Draw(result, "RGBA")
    dd.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255, 22), width=1)
    return result


def _render_polaroid(sprite_bytes: bytes, make, model, year, vtype) -> bytes:
    PH = 860
    photo = _sprite_image(sprite_bytes)
    if photo is not None:
        # Composite over cream so a transparent (no-background) sprite sits
        # cleanly on the film frame instead of turning black on RGB flatten.
        photo = photo.convert("RGBA").resize((PH, PH), Image.LANCZOS)
        base = Image.new("RGBA", (PH, PH), (*POLA_CREAM, 255))
        base.alpha_composite(photo)
        photo = base.convert("RGB")
    else:
        photo = Image.new("RGB", (PH, PH), (236, 229, 218))

    m_side, m_top, m_bot, b = 56, 56, 300, 12
    cw, ch = PH + m_side * 2, m_top + PH + m_bot
    CW, CH = cw + b * 2, ch + b * 2

    # --- build the card (opaque) ---
    card = Image.new("RGB", (CW, CH), POLA_INK)          # dark outer frame edge
    d = ImageDraw.Draw(card)
    d.rectangle([b, b, b + cw - 1, b + ch - 1], fill=POLA_CREAM)
    d.rectangle([b + 6, b + 6, b + cw - 7, b + ch - 7], outline=POLA_CORAL, width=3)

    ox, oy = b, b
    px, py = ox + m_side, oy + m_top
    # On-brand rounded frame + soft vignette so the share snap matches the in-app sprite cards.
    photo = _apply_sprite_vignette(photo)
    PHOTO_R = 44
    photo_round = _rounded(photo, PHOTO_R)
    d.rounded_rectangle([px - 6, py - 6, px + PH + 5, py + PH + 5],
                        radius=PHOTO_R + 6, fill=POLA_INK)   # rounded photo keyline
    card_rgba = card.convert("RGBA")
    card_rgba.alpha_composite(photo_round, (px, py))
    card = card_rgba.convert("RGB")
    d = ImageDraw.Draw(card)

    # caption title (auto-shrink to fit)
    title = f"{(make or '').strip()} {(model or '').strip()}".strip() or "Mystery Ride"
    cap_x, cap_y = px, py + PH + 40
    size = 64
    tf = _brand_font(size, 600)
    while d.textlength(title, font=tf) > PH and size > 30:
        size -= 3
        tf = _brand_font(size, 600)
    d.text((cap_x, cap_y), title, font=tf, fill=POLA_INK)

    y = cap_y + size + 14
    bits = [str(x).strip() for x in (year, vtype)
            if x and str(x).strip().lower() not in ("none", "unknown", "n/a", "")]
    if bits:
        d.text((cap_x, y), "  ·  ".join(bits).upper(), font=_pixel_font(40), fill=POLA_SOFT)

    # branding bottom-right: header logo + Art Garage wordmark, URL beneath
    bf = _brand_font(38, 700)   # match the header wordmark (Fredoka bold 700)
    w1 = d.textlength("Art ", font=bf)
    w2 = d.textlength("Garage", font=bf)
    logo_sz = 58
    gap = 14
    block_w = logo_sz + gap + w1 + w2
    end_x = ox + cw - m_side
    bx = end_x - block_w
    uf = _pixel_font(36)
    url = APP_URL.split("://", 1)[-1]
    url_w = d.textlength(url, font=uf)
    url_y = oy + ch - m_side - 2           # sit close to the card bottom
    brand_top = url_y - 2 - logo_sz        # tuck wordmark line right above URL
    try:
        logo = _rounded(Image.open(_LOGO_PATH).convert("RGBA").resize((logo_sz, logo_sz), Image.LANCZOS), 14)
        card_rgba_tmp = card.convert("RGBA")
        card_rgba_tmp.alpha_composite(logo, (int(bx), int(brand_top)))
        card = card_rgba_tmp.convert("RGB")
        d = ImageDraw.Draw(card)
    except Exception:
        pass
    text_y = brand_top + (logo_sz - 38) / 2 - 4
    tx = bx + logo_sz + gap
    d.text((tx, text_y), "Art ", font=bf, fill=POLA_INK)
    d.text((tx + w1, text_y), "Garage", font=bf, fill=POLA_CORAL)
    d.text((end_x - url_w, url_y), url, font=uf, fill=POLA_CORAL)  # URL beneath branding

    # --- soft shadow + subtle tilt on warm paper ---
    canvas = Image.new("RGB", (POLA_W, POLA_H), POLA_PAPER)
    card_rgba = card.convert("RGBA")
    shadow = Image.new("RGBA", (CW + 80, CH + 80), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rectangle([40, 40, 40 + CW, 40 + CH], fill=(40, 33, 28, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(20))
    layer = Image.new("RGBA", (CW + 80, CH + 80), (0, 0, 0, 0))
    layer.alpha_composite(shadow)
    layer.alpha_composite(card_rgba, (40, 34))
    layer = layer.rotate(_POLA_TILT, resample=Image.BICUBIC, expand=True)
    lx = (POLA_W - layer.width) // 2
    ly = (POLA_H - layer.height) // 2
    canvas.paste(layer, (lx, ly), layer)

    out = BytesIO()
    canvas.save(out, format="PNG")
    return out.getvalue()


@router.get("/s/{share_id}/polaroid.png")
async def shared_polaroid_image(share_id: str):
    """PUBLIC. Branded Polaroid of the shared artwork (OG + downloads)."""
    doc = await db.car_records.find_one(
        {"share_id": share_id, "owner_locked": {"$ne": True}, "visibility": {"$ne": "private"}},
        {"_id": 0, "sprite_image": 1, "user_id": 1,
         "make": 1, "model": 1, "year": 1, "vehicle_type": 1},
    )
    if not doc or not doc.get("sprite_image"):
        raise HTTPException(status_code=404, detail="Shared sprite not found")

    async def _render():
        raw = await _resolve_sprite_bytes(_shared_src(doc))
        if not raw:
            return None
        return await _run_render(_render_polaroid, raw, doc.get("make"),
                                 doc.get("model"), doc.get("year"), doc.get("vehicle_type"))

    media_url, png = await _resolve_share_image(f"polaroid:{share_id}", 86400, _render, doc.get("user_id") or "unknown")
    if media_url:
        return RedirectResponse(media_url, status_code=302)
    if png:
        return Response(content=png, media_type="image/png",
                        headers={"Cache-Control": "public, max-age=3600"})
    raise HTTPException(status_code=404, detail="Sprite unavailable")


@router.get("/s/{share_id}", response_class=HTMLResponse)
async def shared_sprite_page(share_id: str, request: Request):
    """PUBLIC crawler-friendly HTML: OG/Twitter tags + redirect real browsers to the React page."""
    doc = await db.car_records.find_one(
        {"share_id": share_id, "owner_locked": {"$ne": True}, "visibility": {"$ne": "private"}},
        {"_id": 0, "make": 1, "model": 1, "year": 1, "sprite_image": 1},
    )
    if not doc or not doc.get("sprite_image"):
        raise HTTPException(status_code=404, detail="Shared sprite not found")

    base = _base_url(request)
    name = f'{doc.get("make") or ""} {doc.get("model") or ""}'.strip() or "A vehicle"
    year = doc.get("year")
    title = f"{name}" + (f" ({year})" if year else "") + " · Art Garage"
    desc = f"{name} — spotted and rendered into artwork on Art Garage. Scan any vehicle to build your own garage."
    img = f"{base}/api/s/{share_id}/polaroid.png"
    page = f"{base}/s/{share_id}"

    t, d = html.escape(title), html.escape(desc)
    page_url = html.escape(f"{base}/s/{share_id}")
    nonce = secrets.token_urlsafe(16)
    doc_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{t}</title>
<meta name="description" content="{d}"/>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="Art Garage"/>
<meta property="og:title" content="{t}"/>
<meta property="og:description" content="{d}"/>
<meta property="og:image" content="{img}"/>
<meta property="og:image:width" content="1140"/>
<meta property="og:image:height" content="1420"/>
<meta property="og:url" content="{page_url}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{t}"/>
<meta name="twitter:description" content="{d}"/>
<meta name="twitter:image" content="{img}"/>
<link rel="canonical" href="{page_url}"/>
<meta http-equiv="refresh" content="0; url={page_url}"/>
<script nonce="{nonce}">window.location.replace({page!r});</script>
</head>
<body style="font-family:system-ui,sans-serif;background:#fff;color:#333;text-align:center;padding:3rem">
<p>Opening this artwork on <a href="{page_url}">Art Garage</a>…</p>
</body>
</html>"""
    return HTMLResponse(content=doc_html, headers={
        "Content-Security-Policy": (
            f"default-src 'self'; script-src 'nonce-{nonce}'; "
            "style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'"
        )
    })



# ---------------------------------------------------------------------------
# "Share my garage" — a hand-picked collage of up to 6 sprites.
# ---------------------------------------------------------------------------

class GarageShareRequest(BaseModel):
    record_ids: List[str]


async def _user_by_garage_share(share_id: str):
    return await db.users.find_one({"garage_share_id": share_id, "is_locked": {"$ne": True}}, {"_id": 0})


def _collage_src(rec: dict) -> str | None:
    """Sprite image (on its neutral background)."""
    return rec.get("sprite_image")


async def _collage_records(user: dict):
    """Selected records that still exist and have a sprite, in the saved order."""
    ids = user.get("garage_share_records") or []
    if not ids:
        return []
    docs = await db.car_records.find(
        {"id": {"$in": ids}, "user_id": user["user_id"], "sprite_image": {"$ne": None}},
        {"_id": 0, "id": 1, "make": 1, "model": 1, "year": 1, "vehicle_type": 1,
         "color": 1, "sprite_image": 1},
    ).to_list(MAX_COLLAGE * 2)
    by_id = {d["id"]: d for d in docs}
    return [by_id[i] for i in ids if i in by_id][:MAX_COLLAGE]


@router.post("/garage/share-collage")
async def create_garage_share(req: GarageShareRequest, request: Request,
                              user: dict = Depends(current_user)):
    """Owner-only. Saves the hand-picked sprite selection and mints a public link."""
    ids = list(dict.fromkeys([i for i in (req.record_ids or []) if i]))[:MAX_COLLAGE]
    if not ids:
        raise HTTPException(status_code=400, detail="Pick at least one sprite to share.")

    valid = await db.car_records.find(
        {"id": {"$in": ids}, "user_id": user["user_id"], "sprite_image": {"$ne": None}},
        {"_id": 0, "id": 1},
    ).to_list(len(ids))
    valid_ids = {d["id"] for d in valid}
    ordered = [i for i in ids if i in valid_ids]
    if not ordered:
        raise HTTPException(status_code=400, detail="None of the selected vehicles have a sprite.")

    share_id = user.get("garage_share_id") or secrets.token_urlsafe(8)
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"garage_share_id": share_id, "garage_share_records": ordered}},
    )

    base = _base_url(request)
    return {
        "share_id": share_id,
        "share_url": f"{base}/api/gs/{share_id}",   # OG-rich link (share this)
        "page_url": f"{base}/gs/{share_id}",         # direct React page
        "count": len(ordered),
    }


@router.get("/garage-share/{share_id}")
async def get_garage_share(share_id: str):
    """PUBLIC. Collage payload — sprites only, never the source photos."""
    user = await _user_by_garage_share(share_id)
    if not user:
        raise HTTPException(status_code=404, detail="Shared garage not found")
    records = await _collage_records(user)
    if not records:
        raise HTTPException(status_code=404, detail="Shared garage not found")

    total = await db.car_records.count_documents(
        {"user_id": user["user_id"], "sprite_image": {"$ne": None}}
    )
    return {
        "share_id": share_id,
        "owner_name": user.get("name"),
        "owner_picture": user.get("picture"),
        "total_sprites": total,
        "badges": len(user.get("earned_badges") or []),
        "sprites": [
            {
                "id": r["id"],
                "make": r.get("make"),
                "model": r.get("model"),
                "year": r.get("year"),
                "vehicle_type": r.get("vehicle_type") or "Car",
                "color": r.get("color"),
                "sprite_image": _collage_src(r),
            }
            for r in records
        ],
    }


def _load_font(bold: bool, size: int):
    path = (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
    )
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default(size)


def _sprite_image(raw: bytes):
    try:
        return Image.open(BytesIO(raw)).convert("RGBA")
    except Exception:
        return None


async def _resolve_sprite_bytes(sprite_image: str):
    """Sprite may be a data URL (legacy), a stored media URL/path, or an http URL."""
    if not sprite_image:
        return None
    from services.storage import load_bytes_sync
    try:
        return await asyncio.to_thread(load_bytes_sync, sprite_image)
    except Exception:
        return None


def _render_collage(records: list, owner_name: str | None) -> bytes:
    W, H = 1200, 630
    bg = (24, 21, 37, 255)
    accent = (255, 138, 76, 255)      # warm orange
    card = (39, 34, 58, 255)
    text_c = (245, 242, 250, 255)
    muted = (168, 160, 190, 255)

    img = Image.new("RGBA", (W, H), bg)
    draw = ImageDraw.Draw(img)

    # Header
    title_font = _load_font(True, 46)
    sub_font = _load_font(False, 26)
    draw.text((48, 40), "ART GARAGE", font=title_font, fill=accent)
    sub = f"{owner_name}'s garage" if owner_name else "A garage"
    draw.text((50, 96), sub, font=sub_font, fill=text_c)

    # Grid area
    top = 150
    cols, rows = 3, 2
    gx0, gx1 = 40, W - 40
    gy0, gy1 = top, H - 40
    gap = 20
    cell_w = (gx1 - gx0 - gap * (cols - 1)) / cols
    cell_h = (gy1 - gy0 - gap * (rows - 1)) / rows

    for idx, rec in enumerate(records[:MAX_COLLAGE]):
        r, c = divmod(idx, cols)
        x = gx0 + c * (cell_w + gap)
        y = gy0 + r * (cell_h + gap)
        draw.rounded_rectangle(
            [x, y, x + cell_w, y + cell_h], radius=18, fill=card
        )
        sprite = _sprite_image(rec.get("_sprite_bytes"))
        if sprite is not None:
            pad = 20
            max_w, max_h = int(cell_w - pad * 2), int(cell_h - pad * 2 - 22)
            sp = sprite.copy()
            sp.thumbnail((max_w, max_h), Image.LANCZOS)
            px = int(x + (cell_w - sp.width) / 2)
            py = int(y + (cell_h - 22 - sp.height) / 2)
            img.paste(sp, (px, py), sp)
        # caption
        cap_font = _load_font(True, 20)
        name = " ".join([str(rec.get("make") or ""), str(rec.get("model") or "")]).strip()
        if name:
            tw = draw.textlength(name, font=cap_font)
            while tw > cell_w - 24 and len(name) > 4:
                name = name[:-2]
                tw = draw.textlength(name + "…", font=cap_font)
            if tw > cell_w - 24:
                name += "…"
            draw.text(
                (x + (cell_w - draw.textlength(name, font=cap_font)) / 2, y + cell_h - 30),
                name, font=cap_font, fill=muted,
            )

    out = BytesIO()
    img.convert("RGB").save(out, format="PNG")
    return out.getvalue()


@router.get("/gs/{share_id}/collage.png")
async def garage_collage_image(share_id: str):
    """PUBLIC. Branded collage PNG for OG/Twitter previews."""
    user = await _user_by_garage_share(share_id)
    if not user:
        raise HTTPException(status_code=404, detail="Shared garage not found")

    async def _render():
        records = await _collage_records(user)
        if not records:
            return None
        for rec in records:
            rec["_sprite_bytes"] = await _resolve_sprite_bytes(_collage_src(rec))
        return await _run_render(_render_collage, records, user.get("name"))

    media_url, png = await _resolve_share_image(f"collage:{share_id}", 3600, _render, user.get("user_id") or "unknown")
    if media_url:
        return RedirectResponse(media_url, status_code=302)
    if png:
        return Response(content=png, media_type="image/png",
                        headers={"Cache-Control": "public, max-age=3600"})
    raise HTTPException(status_code=404, detail="Shared garage not found")


@router.get("/gs/{share_id}", response_class=HTMLResponse)
async def garage_share_page(share_id: str, request: Request):
    """PUBLIC crawler HTML: OG/Twitter tags + redirect real browsers to the React page."""
    user = await _user_by_garage_share(share_id)
    records = await _collage_records(user) if user else []
    if not user or not records:
        raise HTTPException(status_code=404, detail="Shared garage not found")

    base = _base_url(request)
    owner = user.get("name") or "A driver"
    title = f"{owner}'s garage · Art Garage"
    desc = f"{owner} rendered {len(records)} vehicle{'s' if len(records) != 1 else ''} into artwork on Art Garage. Scan any vehicle to build your own garage."
    img = f"{base}/api/gs/{share_id}/collage.png"
    page = f"{base}/gs/{share_id}"

    t, d = html.escape(title), html.escape(desc)
    page_url = html.escape(page)
    nonce = secrets.token_urlsafe(16)
    doc_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{t}</title>
<meta name="description" content="{d}"/>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="Art Garage"/>
<meta property="og:title" content="{t}"/>
<meta property="og:description" content="{d}"/>
<meta property="og:image" content="{img}"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta property="og:url" content="{page_url}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{t}"/>
<meta name="twitter:description" content="{d}"/>
<meta name="twitter:image" content="{img}"/>
<link rel="canonical" href="{page_url}"/>
<meta http-equiv="refresh" content="0; url={page_url}"/>
<script nonce="{nonce}">window.location.replace({page!r});</script>
</head>
<body style="font-family:system-ui,sans-serif;background:#fff;color:#333;text-align:center;padding:3rem">
<p>Opening this garage on <a href="{page_url}">Art Garage</a>…</p>
</body>
</html>"""
    return HTMLResponse(content=doc_html, headers={
        "Content-Security-Policy": (
            f"default-src 'self'; script-src 'nonce-{nonce}'; "
            "style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'"
        )
    })
