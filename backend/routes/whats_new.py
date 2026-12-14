"""What's New (patch notes): admins draft (AI via their own Gemini key) and publish;
members read published notes and get an 'app_update' notification."""
import asyncio
import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel, Field

from core.config import GOOGLE_TEXT_MODEL
from core.db import db
from core.deps import current_user, require_admin
from services.byok import decrypt_user_key
from services.gemini_client import generate_text
from services.notifications import notify

router = APIRouter()
log = logging.getLogger("whats_new")
CHANGELOG = Path(__file__).resolve().parents[2] / "memory" / "CHANGELOG.md"
_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_TASKS = set()


class NoteItem(BaseModel):
    kind: Literal["new", "improved", "fixed"] = "improved"
    text: str = Field(min_length=1, max_length=300)


class NoteBody(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(default="", max_length=600)
    items: List[NoteItem] = Field(default_factory=list, max_length=30)


class DraftRequest(BaseModel):
    notes: str = Field(default="", max_length=6000)      # optional rough notes instead of the change log
    suggestion: str = Field(default="", max_length=1000)  # revise the current draft
    current: Optional[NoteBody] = None


def _public(doc: dict) -> dict:
    return {k: doc.get(k) for k in ("id", "title", "summary", "items", "status", "created_at",
                                    "updated_at", "published_at", "version")}


PUBLIC_LIMIT = 20  # releases shown on What's New (older ones stay stored for admins)


async def ensure_indexes():
    await db.whats_new.create_index([("status", 1), ("published_at", -1)])
    await db.whats_new.create_index("id")
    try:  # one release per version number (publish retries on a clash)
        await db.whats_new.create_index("version", unique=True, name="version_unique",
                                        partialFilterExpression={"version": {"$type": "string"}})
    except Exception as e:  # noqa: BLE001 — existing duplicates must not block startup
        log.warning("whats_new version index not created: %s", e)


def _next_version(last: Optional[str], items: list) -> str:
    """1.0.0 first; any 'new' item bumps minor, otherwise patch."""
    try:
        major, minor, patch = (int(x) for x in (last or "").split("."))
    except ValueError:
        return "1.0.0"
    if any(i.get("kind") == "new" for i in items or []):
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


async def _since_date() -> str:
    last = await db.whats_new.find_one({"status": "published"}, {"published_at": 1}, sort=[("published_at", -1)])
    return (last or {}).get("published_at", "")[:10]


def _changelog_since(since: str) -> str:
    """Change-log lines dated on/after `since` (entry date, else the section header date)."""
    if not CHANGELOG.exists():
        return ""
    out, section = [], ""
    for line in CHANGELOG.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            m = _DATE.search(line)
            section = m.group(1) if m else section
            continue
        if not line.strip().startswith("-"):
            continue
        m = _DATE.match(line.strip("- ").strip())
        day = m.group(1) if m else section
        if day and day >= (since or "0000"):
            out.append(line.strip())
    return "\n".join(out)[:12000]  # CHANGELOG is newest-first: keep the newest lines


@router.get("/whats-new")
async def list_published():
    docs = await db.whats_new.find({"status": "published"}, {"_id": 0}).sort("published_at", -1).to_list(PUBLIC_LIMIT)
    return [_public(d) for d in docs]


@router.get("/whats-new/unseen")
async def latest_unseen(user: dict = Depends(current_user)):
    """Newest release this member hasn't seen (only releases after they joined)."""
    if user.get("is_guest"):
        return {"note": None}
    seen = user.get("whats_new_seen_at") or user.get("created_at") or ""
    doc = await db.whats_new.find_one({"status": "published", "published_at": {"$gt": seen}}, {"_id": 0},
                                      sort=[("published_at", -1)])
    return {"note": _public(doc) if doc else None}


@router.post("/whats-new/seen")
async def mark_seen(user: dict = Depends(current_user)):
    if user.get("is_guest"):
        return {"status": "ok"}
    last = await db.whats_new.find_one({"status": "published"}, {"published_at": 1}, sort=[("published_at", -1)])
    if last:
        await db.users.update_one({"user_id": user["user_id"]}, {"$max": {"whats_new_seen_at": last["published_at"]}})
    return {"status": "ok"}


@router.get("/admin/whats-new")
async def list_all(_: dict = Depends(require_admin)):
    docs = await db.whats_new.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    return {"notes": [_public(d) for d in docs], "since": await _since_date()}


@router.post("/admin/whats-new")
async def create_note(body: NoteBody, _: dict = Depends(require_admin)):
    now = datetime.now(timezone.utc).isoformat()
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "status": "draft", "created_at": now, "updated_at": now}
    await db.whats_new.insert_one(dict(doc))
    return _public(doc)


@router.put("/admin/whats-new/{note_id}")
async def update_note(note_id: str, body: NoteBody, _: dict = Depends(require_admin)):
    res = await db.whats_new.update_one(
        {"id": note_id}, {"$set": {**body.model_dump(), "updated_at": datetime.now(timezone.utc).isoformat()}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Note not found")
    return _public(await db.whats_new.find_one({"id": note_id}, {"_id": 0}))


@router.delete("/admin/whats-new/{note_id}")
async def delete_draft(note_id: str, _: dict = Depends(require_admin)):
    res = await db.whats_new.delete_one({"id": note_id, "status": "draft"})
    if not res.deleted_count:
        raise HTTPException(status_code=409, detail="Only drafts can be deleted.")
    return {"status": "deleted"}


async def _notify_everyone(note: dict):
    body = note.get("summary") or "See what's changed in Art Garage."
    async for u in db.users.find({"is_guest": {"$ne": True}, "deleted": {"$ne": True}}, {"user_id": 1}):
        try:
            await notify(u["user_id"], "app_update", f"What's new in {note.get('version', '')}: {note['title']}".replace(" in :", ":"), body[:180], "Sparkles",
                         link="/whats-new", dedupe_key=f"whatsnew:{note['id']}")
        except Exception as e:  # noqa: BLE001 — one failed user must not stop the rest
            log.warning("whats-new notify failed for %s: %s", u.get("user_id"), e)


@router.post("/admin/whats-new/{note_id}/publish")
async def publish_note(note_id: str, _: dict = Depends(require_admin)):
    now = datetime.now(timezone.utc).isoformat()
    draft = await db.whats_new.find_one({"id": note_id, "status": "draft"}, {"items": 1})
    if not draft:
        raise HTTPException(status_code=409, detail="This note is already published or doesn't exist.")
    # One publish at a time (short-lived lock doc), so version numbers and publish order always agree.
    lock = {"_id": "whats_new_publish_lock"}
    stale = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat()
    await db.app_meta.delete_one({**lock, "at": {"$lt": stale}})
    try:
        await db.app_meta.insert_one({**lock, "at": datetime.now(timezone.utc).isoformat()})
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Another release is publishing right now. Please try again in a moment.")
    try:
        last = await db.whats_new.find_one({"status": "published", "version": {"$exists": True}}, {"version": 1},
                                           sort=[("published_at", -1)])
        version = _next_version((last or {}).get("version"), draft.get("items"))
        for _ in range(5):
            now = datetime.now(timezone.utc).isoformat()
            try:
                res = await db.whats_new.update_one({"id": note_id, "status": "draft"},
                                                    {"$set": {"status": "published", "published_at": now,
                                                              "updated_at": now, "version": version}})
                break
            except DuplicateKeyError:  # an older release already holds this number; take the next one
                version = _next_version(version, draft.get("items"))
        else:
            raise HTTPException(status_code=409, detail="Couldn't pick a version number. Please try again.")
    finally:
        await db.app_meta.delete_one(lock)
    if not res.modified_count:
        raise HTTPException(status_code=409, detail="This note is already published or doesn't exist.")
    note = await db.whats_new.find_one({"id": note_id}, {"_id": 0})
    task = asyncio.create_task(_notify_everyone(note))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return _public(note)


_SYSTEM = (
    "You write friendly release notes ('What's New') for Art Garage, a web app where car spotters scan vehicles, "
    "collect AI artwork, record routes and join meetups. Audience: everyday members, not developers. Use plain, "
    "warm language; describe what members can now do or what got better. Never mention code, files, servers, "
    "databases, APIs, providers, internal tools, admin-only features, security internals or test accounts. Skip "
    "purely internal or admin changes entirely. Return JSON only: {\"title\": short title (max 60 chars), "
    "\"summary\": one or two sentences, \"items\": [{\"kind\": \"new\"|\"improved\"|\"fixed\", \"text\": one "
    "short sentence}]} with at most 10 items, most notable first."
)


@router.post("/admin/whats-new/draft")
async def ai_draft(req: DraftRequest, admin: dict = Depends(require_admin)):
    """Draft (or revise) release notes with the admin's own saved Gemini key."""
    api_key = decrypt_user_key(admin)
    if not api_key:
        raise HTTPException(status_code=403, detail="Add your Gemini API key in Settings to draft with AI.")
    if req.current and req.suggestion.strip():
        prompt = ("Revise these release notes following the requested changes. Keep the same JSON shape.\n\n"
                  f"CURRENT NOTES:\n{req.current.model_dump_json()}\n\nREQUESTED CHANGES:\n{req.suggestion.strip()}")
    else:
        source = req.notes.strip() or _changelog_since(await _since_date())
        if not source:
            raise HTTPException(status_code=404, detail="No changes found since the last release. Type rough notes to draft from.")
        prompt = f"Write release notes from these changes (developer change log):\n\n{source}"
    try:
        raw = await generate_text(model_google=GOOGLE_TEXT_MODEL, system=_SYSTEM, prompt=prompt,
                                  temperature=0.4, json_mode=True, api_key=api_key)
        data = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
        return NoteBody(
            title=str(data.get("title") or "What's new")[:120],
            summary=str(data.get("summary") or "")[:600],
            items=[NoteItem(kind=i.get("kind") if i.get("kind") in ("new", "improved", "fixed") else "improved",
                            text=str(i.get("text"))[:300]) for i in (data.get("items") or [])[:30] if i.get("text")],
        ).model_dump()
    except Exception as e:  # noqa: BLE001 — surface a friendly message
        log.error("whats-new AI draft failed: %s", e)
        raise HTTPException(status_code=502, detail="The AI couldn't draft notes just now. Please try again.")
