import uuid
from datetime import datetime, timezone
from typing import Optional, Dict

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, EmailStr, Field

from core.db import db
from core.deps import current_user
from core.ratelimit import enforce_support_rate
from services.email import admin_forward

router = APIRouter()


class DMCARequest(BaseModel):
    request_id: Optional[str] = Field(default=None, max_length=64)  # client retry key
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    copyrighted_work: str = Field(min_length=1, max_length=3000)
    infringing_url: str = Field(min_length=1, max_length=1000)
    description: str = Field(default="", max_length=5000)
    good_faith: bool
    accuracy: bool
    signature: str = Field(min_length=1, max_length=200)


CONTACT_CATEGORIES = {"bug", "feature", "question", "other"}


class ContactRequest(BaseModel):
    request_id: Optional[str] = Field(default=None, max_length=64)  # client retry key
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    category: str = Field(default="question")
    subject: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=5000)


class BugRequest(BaseModel):
    request_id: Optional[str] = Field(default=None, max_length=64)  # client retry key
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    summary: str = Field(min_length=1, max_length=200)
    steps: str = Field(min_length=1, max_length=5000)
    where: str = Field(default="", max_length=1000)
    environment: str = Field(default="", max_length=300)
    context: Optional[Dict[str, str]] = None


def _clean_context(ctx):
    """Keep a small map of short string values (auto-captured client context)."""
    if not isinstance(ctx, dict):
        return {}
    out = {}
    for k, v in list(ctx.items())[:12]:
        if v is None:
            continue
        out[str(k)[:40]] = str(v)[:1000]
    return out


def _record_id(prefix: str, req) -> str:
    """Stable id for a client retry (same request_id -> same record), else random."""
    if req.request_id:
        import hashlib
        return f"{prefix}_{hashlib.sha256(req.request_id.encode()).hexdigest()[:12]}"
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


async def _save_and_forward(coll, record: dict, kind: str, pairs, reply_to: str):
    """Insert once per retry key and forward to the admin inbox; roll back if forwarding fails
    so a retry starts clean instead of duplicating."""
    # Only a row whose forward completed counts as "already received"; a half-finished one is retried.
    if await coll.find_one({"id": record["id"], "forwarded": True}, {"_id": 1}):
        return {"status": "received", "reference_id": record["id"]}
    await coll.update_one({"id": record["id"]}, {"$setOnInsert": dict(record)}, upsert=True)
    try:
        await admin_forward(kind, pairs, reply_to=reply_to)
    except Exception:
        await coll.delete_one({"id": record["id"], "forwarded": {"$ne": True}})
        raise
    await coll.update_one({"id": record["id"]}, {"$set": {"forwarded": True}})
    return {"status": "received", "reference_id": record["id"]}


@router.post("/support/bug")
async def submit_bug(req: BugRequest, request: Request):
    await enforce_support_rate(request)
    record = {
        "id": _record_id("bug", req),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "name": req.name.strip(),
        "email": str(req.email),
        "summary": req.summary.strip(),
        "steps": req.steps.strip(),
        "where": (req.where or "").strip(),
        "environment": (req.environment or "").strip(),
        "context": _clean_context(req.context),
        "read": False,
    }
    return await _save_and_forward(db.bug_reports, record, "bug report", [
        ("Reference", record["id"]),
        ("From", record["name"]),
        ("Email", record["email"]),
        ("Summary", record["summary"]),
        ("Steps", record["steps"]),
        ("Where", record["where"]),
        ("Environment", record["environment"]),
    ], record["email"])


@router.post("/support/dmca")
async def submit_dmca(req: DMCARequest, request: Request):
    await enforce_support_rate(request)
    if not (req.good_faith and req.accuracy):
        raise HTTPException(status_code=400, detail="You must agree to both statements to submit a request.")

    record = {
        "id": _record_id("dmca", req),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "name": req.name.strip(),
        "email": str(req.email),
        "copyrighted_work": req.copyrighted_work.strip(),
        "infringing_url": req.infringing_url.strip(),
        "description": (req.description or "").strip(),
        "good_faith": req.good_faith,
        "accuracy": req.accuracy,
        "signature": req.signature.strip(),
        "read": False,
    }
    return await _save_and_forward(db.dmca_requests, record, "DMCA request", [
        ("Reference", record["id"]),
        ("From", record["name"]),
        ("Email", record["email"]),
        ("Copyrighted work", record["copyrighted_work"]),
        ("Infringing URL", record["infringing_url"]),
        ("Description", record["description"]),
        ("Signature", record["signature"]),
    ], record["email"])


@router.post("/support/contact")
async def submit_contact(req: ContactRequest, request: Request):
    await enforce_support_rate(request)
    category = req.category if req.category in CONTACT_CATEGORIES else "question"
    record = {
        "id": _record_id("msg", req),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "name": req.name.strip(),
        "email": str(req.email),
        "category": category,
        "subject": req.subject.strip(),
        "message": req.message.strip(),
        "read": False,
    }
    return await _save_and_forward(db.support_requests, record, "contact message", [
        ("Reference", record["id"]),
        ("From", record["name"]),
        ("Email", record["email"]),
        ("Category", record["category"]),
        ("Subject", record["subject"]),
        ("Message", record["message"]),
    ], record["email"])


class AppealRequest(BaseModel):
    field: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1, max_length=2000)
    reason: str = Field(default="", max_length=500)
    context: str = Field(default="", max_length=80)


@router.post("/moderation/appeal")
async def submit_appeal(req: AppealRequest, request: Request, user: dict = Depends(current_user)):
    """A member flags a wrongly-rejected text entry for owner review. One-tap:
    we store the rejected text, the moderation reason, and which field it came
    from. Surfaces in the admin Inbox alongside messages/bug reports."""
    await enforce_support_rate(request)
    record = {
        "id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "user_id": user.get("user_id"),
        "user_name": user.get("name"),
        "user_email": user.get("email"),
        "field": req.field.strip()[:60],
        "text": req.text.strip()[:2000],
        "reason": req.reason.strip()[:500],
        "context": req.context.strip()[:80],
        "read": False,
        "archived": False,
    }
    await db.moderation_appeals.insert_one(dict(record))
    return {"status": "received", "reference_id": record["id"]}
