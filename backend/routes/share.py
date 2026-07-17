import base64
import html
import secrets

from fastapi import APIRouter, HTTPException, Depends, Request
from starlette.responses import Response, HTMLResponse

from core.db import db
from core.deps import current_user

router = APIRouter()


def _base_url(request: Request) -> str:
    """Absolute external origin (honors proxy forwarded proto/host)."""
    base = str(request.base_url).rstrip("/")
    proto = request.headers.get("x-forwarded-proto")
    if proto:
        scheme = proto.split(",")[0].strip()
        if base.startswith("http://") and scheme == "https":
            base = "https://" + base[len("http://"):]
    return base


def _decode_data_url(data_url: str):
    """('image/png', bytes) from a data URL; defaults to png."""
    mime = "image/png"
    payload = data_url
    if data_url.startswith("data:"):
        header, _, payload = data_url.partition(",")
        if ";" in header and ":" in header:
            mime = header[5:].split(";")[0] or "image/png"
    try:
        return mime, base64.b64decode(payload)
    except Exception:
        raise HTTPException(status_code=404, detail="Sprite unavailable")


@router.post("/garage/{record_id}/share")
async def create_share_link(record_id: str, request: Request, user: dict = Depends(current_user)):
    """Owner-only. Mints (idempotently) a public share id for a record's SPRITE."""
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    if not doc.get("sprite_image"):
        raise HTTPException(status_code=400, detail="Only vehicles with a pixel sprite can be shared.")

    share_id = doc.get("share_id")
    if not share_id:
        share_id = secrets.token_urlsafe(8)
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
    doc = await db.car_records.find_one({"share_id": share_id}, {"_id": 0})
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
        "sprite_image": doc.get("sprite_image"),
        "owner_id": doc.get("user_id"),
        "owner_name": doc.get("user_name"),
    }


@router.get("/s/{share_id}/sprite.png")
async def shared_sprite_image(share_id: str):
    """PUBLIC. Raw sprite bytes for OG/Twitter image previews."""
    doc = await db.car_records.find_one(
        {"share_id": share_id}, {"_id": 0, "sprite_image": 1}
    )
    if not doc or not doc.get("sprite_image"):
        raise HTTPException(status_code=404, detail="Shared sprite not found")
    mime, raw = _decode_data_url(doc["sprite_image"])
    return Response(content=raw, media_type=mime,
                    headers={"Cache-Control": "public, max-age=86400"})


@router.get("/s/{share_id}", response_class=HTMLResponse)
async def shared_sprite_page(share_id: str, request: Request):
    """PUBLIC crawler-friendly HTML: OG/Twitter tags + redirect real browsers to the React page."""
    doc = await db.car_records.find_one(
        {"share_id": share_id},
        {"_id": 0, "make": 1, "model": 1, "year": 1, "sprite_image": 1},
    )
    if not doc or not doc.get("sprite_image"):
        raise HTTPException(status_code=404, detail="Shared sprite not found")

    base = _base_url(request)
    name = f'{doc.get("make") or ""} {doc.get("model") or ""}'.strip() or "A vehicle"
    year = doc.get("year")
    title = f"{name}" + (f" ({year})" if year else "") + " · PixelGarage"
    desc = f"{name} — spotted and pixel-forged into a cel-shaded sprite on PixelGarage. Scan any vehicle to build your own pixel garage."
    img = f"{base}/api/s/{share_id}/sprite.png"
    page = f"{base}/s/{share_id}"

    t, d = html.escape(title), html.escape(desc)
    page_url = html.escape(f"{base}/s/{share_id}")
    doc_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{t}</title>
<meta name="description" content="{d}"/>
<meta property="og:type" content="website"/>
<meta property="og:site_name" content="PixelGarage"/>
<meta property="og:title" content="{t}"/>
<meta property="og:description" content="{d}"/>
<meta property="og:image" content="{img}"/>
<meta property="og:image:width" content="1024"/>
<meta property="og:image:height" content="1024"/>
<meta property="og:url" content="{page_url}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{t}"/>
<meta name="twitter:description" content="{d}"/>
<meta name="twitter:image" content="{img}"/>
<link rel="canonical" href="{page_url}"/>
<meta http-equiv="refresh" content="0; url={page_url}"/>
<script>window.location.replace({page!r});</script>
</head>
<body style="font-family:system-ui,sans-serif;background:#fff;color:#333;text-align:center;padding:3rem">
<p>Opening this sprite on <a href="{page_url}">PixelGarage</a>…</p>
</body>
</html>"""
    return HTMLResponse(content=doc_html)
