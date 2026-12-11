from core.db import db


async def attach_live_frames(docs):
    """Set each doc's user_avatar_frame to its owner's current frame."""
    ids = list({d.get("user_id") for d in docs if d.get("user_id")})
    if not ids:
        return
    frames = {u["user_id"]: u.get("avatar_frame")
              async for u in db.users.find({"user_id": {"$in": ids}}, {"_id": 0, "user_id": 1, "avatar_frame": 1})}
    for d in docs:
        if d.get("user_id") in frames:
            d["user_avatar_frame"] = frames[d["user_id"]]
