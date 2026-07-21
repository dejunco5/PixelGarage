from fastapi import APIRouter, Depends

from core.deps import current_user
from services.spotlights import get_active_spotlight

router = APIRouter()


@router.get("/spotlight/active")
async def spotlight_active(user: dict = Depends(current_user)):
    """The current week's vehicle spotlight + the user's weekly progress."""
    return {"active": await get_active_spotlight(user)}
