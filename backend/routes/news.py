from fastapi import APIRouter, Depends

from core.deps import optional_user
from services.news import get_news_feed

router = APIRouter()


@router.get("/news")
async def news_feed(vehicle_type: str | None = None, user: dict = Depends(optional_user)):
    """Aggregated news articles from admin-configured RSS feeds. Public read.
    Optional ?vehicle_type= filters the cached, already-merged list — no
    per-type cache entries or extra fetches."""
    articles = await get_news_feed()
    if vehicle_type:
        articles = [a for a in articles if a["vehicle_type"] == vehicle_type]
    return {"articles": articles}
