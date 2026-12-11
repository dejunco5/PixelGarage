import re

from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument

from core.db import db
from core.deps import require_admin
from models.schemas import NewsSourceCreate, NewsSourceUpdate
from services.news import invalidate_news_cache

router = APIRouter()


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


async def _unique_source_id(name: str) -> str:
    base = _slugify(name) or "source"
    candidate, n = base, 2
    while await db.news_sources.find_one({"id": candidate}):
        candidate, n = f"{base}-{n}", n + 1
    return candidate


def _norm_url(url: str) -> str:
    from urllib.parse import urlparse
    p = urlparse((url or "").strip())
    return f"{p.scheme.lower()}://{(p.netloc or '').lower()}{p.path.rstrip('/')}{'?' + p.query if p.query else ''}"


async def _reject_duplicate(url: str, exclude_id: str = None):
    target = _norm_url(url)
    async for src in db.news_sources.find({}, {"_id": 0, "id": 1, "url": 1, "name": 1}):
        if src.get("id") != exclude_id and _norm_url(src.get("url")) == target:
            raise HTTPException(status_code=409, detail=f"That feed is already added as \"{src.get('name')}\".")


async def _require_feed(url: str):
    from services.news import check_feed_url
    try:
        await check_feed_url(url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"That feed can't be used: {e}.")


@router.get("/admin/news-sources")
async def list_news_sources(_: dict = Depends(require_admin)):
    sources = await db.news_sources.find({}).sort("sort_order", 1).to_list(200)
    for s in sources:
        s.pop("_id", None)
    return sources


@router.post("/admin/news-sources")
async def create_news_source(body: NewsSourceCreate, _: dict = Depends(require_admin)):
    await _reject_duplicate(body.url)
    await _require_feed(body.url)
    source_id = await _unique_source_id(body.name)
    last = await db.news_sources.find_one({}, sort=[("sort_order", -1)])
    next_order = (last["sort_order"] + 1) if last else 0
    doc = {
        "id": source_id, "name": body.name, "url": body.url, "sort_order": next_order,
        "enabled": True, "vehicle_type": body.vehicle_type,
    }
    await db.news_sources.insert_one(doc)
    await invalidate_news_cache()
    doc.pop("_id", None)
    return doc


@router.post("/admin/news-sources/reorder")
async def reorder_news_sources(body: dict, _: dict = Depends(require_admin)):
    # Must stay registered BEFORE /{source_id} — FastAPI matches path routes
    # in declaration order, and {source_id} would otherwise swallow this
    # literal "/reorder" path as source_id="reorder" (confirmed by testing).
    order = body.get("order") or []
    if not isinstance(order, list) or not order:
        raise HTTPException(status_code=400, detail="order must be a non-empty list of source ids.")
    for index, source_id in enumerate(order):
        await db.news_sources.update_one({"id": source_id}, {"$set": {"sort_order": index}})
    await invalidate_news_cache()
    return {"ok": True}


@router.post("/admin/news-sources/{source_id}")
async def update_news_source(source_id: str, body: NewsSourceUpdate, _: dict = Depends(require_admin)):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update.")
    if updates.get("url"):
        current = await db.news_sources.find_one({"id": source_id}, {"_id": 0, "url": 1}) or {}
        if updates["url"] != current.get("url"):
            await _reject_duplicate(updates["url"], exclude_id=source_id)
            await _require_feed(updates["url"])
    result = await db.news_sources.find_one_and_update(
        {"id": source_id}, {"$set": updates}, return_document=ReturnDocument.AFTER
    )
    if not result:
        raise HTTPException(status_code=404, detail="Unknown source.")
    await invalidate_news_cache()
    result.pop("_id", None)
    return result


@router.post("/admin/news-sources/{source_id}/delete")
async def delete_news_source(source_id: str, _: dict = Depends(require_admin)):
    result = await db.news_sources.delete_one({"id": source_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Unknown source.")
    await invalidate_news_cache()
    return {"ok": True}
