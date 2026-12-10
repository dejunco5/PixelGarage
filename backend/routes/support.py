import uuid
from datetime import datetime, timezone
from typing import Optional, Dict

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, EmailStr, Field

from core.db import db
from core.deps import current_user
from core.ratelimit import enforce_support_rate
from services.email import fire_admin_forward

router = APIRouter()


class DMCARequest(BaseModel):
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
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    category: str = Field(default="question")
    subject: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=5000)


class BugRequest(BaseModel):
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


@router.post("/support/bug")
async def submit_bug(req: BugRequest, request: Request):
    await enforce_support_rate(request)
    record = {
        "id": f"bug_{uuid.uuid4().hex[:12]}",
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
    await db.bug_reports.insert_one(dict(record))
    fire_admin_forward("bug report", [
        ("Reference", record["id"]),
        ("From", record["name"]),
        ("Email", record["email"]),
        ("Summary", record["summary"]),
        ("Steps", record["steps"]),
        ("Where", record["where"]),
        ("Environment", record["environment"]),
    ], reply_to=record["email"])
    return {"status": "received", "reference_id": record["id"]}


@router.post("/support/dmca")
async def submit_dmca(req: DMCARequest, request: Request):
    await enforce_support_rate(request)
    if not (req.good_faith and req.accuracy):
        raise HTTPException(status_code=400, detail="You must agree to both statements to submit a request.")

    record = {
        "id": f"dmca_{uuid.uuid4().hex[:12]}",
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
    await db.dmca_requests.insert_one(dict(record))
    fire_admin_forward("DMCA request", [
        ("Reference", record["id"]),
        ("From", record["name"]),
        ("Email", record["email"]),
        ("Copyrighted work", record["copyrighted_work"]),
        ("Infringing URL", record["infringing_url"]),
        ("Description", record["description"]),
        ("Signature", record["signature"]),
    ], reply_to=record["email"])
    return {"status": "received", "reference_id": record["id"]}


@router.post("/support/contact")
async def submit_contact(req: ContactRequest, request: Request):
    await enforce_support_rate(request)
    category = req.category if req.category in CONTACT_CATEGORIES else "question"
    record = {
        "id": f"msg_{uuid.uuid4().hex[:12]}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "name": req.name.strip(),
        "email": str(req.email),
        "category": category,
        "subject": req.subject.strip(),
        "message": req.message.strip(),
        "read": False,
    }
    await db.support_requests.insert_one(dict(record))
    fire_admin_forward("contact message", [
        ("Reference", record["id"]),
        ("From", record["name"]),
        ("Email", record["email"]),
        ("Category", record["category"]),
        ("Subject", record["subject"]),
        ("Message", record["message"]),
    ], reply_to=record["email"])
    return {"status": "received", "reference_id": record["id"]}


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
