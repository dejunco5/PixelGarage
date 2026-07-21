import asyncio

from fastapi import APIRouter, HTTPException, Response

from services.storage import _get, APP_NAME

router = APIRouter()


@router.get("/media/{path:path}")
async def media(path: str):
    """PUBLIC image proxy. Streams a stored object with long-lived caching so
    browsers/CDN cache it (paths are unguessable UUIDs). Only serves objects
    under this app's prefix."""
    if not path.startswith(APP_NAME + "/") or ".." in path:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        data, content_type = await asyncio.to_thread(_get, path)
    except Exception:
        raise HTTPException(status_code=404, detail="Not found")
    return Response(
        content=data,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
