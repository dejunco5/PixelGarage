from fastapi import Request, HTTPException

import auth as auth_mod
from .db import db
from services.users import user_is_admin


async def current_user(request: Request) -> dict:
    return await auth_mod.get_current_user(request, db)


async def require_admin(request: Request) -> dict:
    user = await auth_mod.get_current_user(request, db)
    if not user_is_admin(user):
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user
