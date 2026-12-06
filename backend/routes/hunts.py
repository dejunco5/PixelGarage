from fastapi import APIRouter, Depends

from core.deps import current_user
from services.hunts import get_active_hunt

router = APIRouter()


@router.get("/hunts/active")
async def hunts_active(user: dict = Depends(current_user)):
    """The active holiday hunt with per-step progress, or {active: null}."""
    hunt = await get_active_hunt(user)
    return {"active": hunt}
