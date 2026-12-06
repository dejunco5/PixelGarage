from fastapi import Request, HTTPException

import auth as auth_mod
from .db import db
from services.users import user_is_admin


async def current_user(request: Request) -> dict:
    return await auth_mod.get_current_user(request, db)


_ANON_USER = {"user_id": None, "is_guest": True, "is_anonymous": True, "name": "Guest", "preferences": {}}


async def optional_user(request: Request) -> dict:
    """For public READ endpoints only. Returns the real signed-in user, or a
    synthetic anonymous principal (no DB row, no cookie) when there is no valid
    session. Writes MUST stay on current_user; the demo_readonly middleware also
    hard-blocks anonymous/guest writes as a second barrier."""
    try:
        return await auth_mod.get_current_user(request, db)
    except HTTPException:
        return dict(_ANON_USER)


async def require_admin(request: Request) -> dict:
    user = await auth_mod.get_current_user(request, db)
    if not user_is_admin(user):
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user
