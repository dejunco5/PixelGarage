from fastapi import APIRouter, Depends

from core.deps import optional_user
from services.spotlights import get_active_spotlight

router = APIRouter()


@router.get("/spotlight/active")
async def spotlight_active(user: dict = Depends(optional_user)):
    """The current week's vehicle spotlight + the user's weekly progress.
    Public — guests see the spotlight (with zero progress) as a sign-up hook."""
    return {"active": await get_active_spotlight(user)}
