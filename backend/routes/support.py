import uuid
import asyncio
import logging
from datetime import datetime, timezone

import resend
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from core.db import db
from core.config import RESEND_API_KEY, SENDER_EMAIL, DMCA_CONTACT_EMAIL

logger = logging.getLogger(__name__)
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


def _esc(v: str) -> str:
    return (
        str(v or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _send_email(record: dict) -> None:
    resend.api_key = RESEND_API_KEY
    rows = "".join(
        f'<tr><td style="padding:6px 12px;font-weight:bold;vertical-align:top;">{_esc(k)}</td>'
        f'<td style="padding:6px 12px;">{_esc(v)}</td></tr>'
        for k, v in [
            ("Reference ID", record["id"]),
            ("Submitted", record["created_at"]),
            ("Name", record["name"]),
            ("Email", record["email"]),
            ("Copyrighted work", record["copyrighted_work"]),
            ("Infringing URL", record["infringing_url"]),
            ("Description", record["description"]),
            ("Good-faith statement", "Yes" if record["good_faith"] else "No"),
            ("Accuracy statement", "Yes" if record["accuracy"] else "No"),
            ("Electronic signature", record["signature"]),
        ]
    )
    html = (
        '<div style="font-family:Arial,sans-serif;color:#222;">'
        '<h2 style="margin:0 0 12px;">New DMCA takedown request</h2>'
        '<table style="border-collapse:collapse;border:1px solid #ddd;">'
        f"{rows}</table></div>"
    )
    resend.Emails.send({
        "from": SENDER_EMAIL,
        "to": [DMCA_CONTACT_EMAIL],
        "reply_to": record["email"],
        "subject": f"[DMCA] Takedown request from {record['name']}",
        "html": html,
    })


@router.post("/support/dmca")
async def submit_dmca(req: DMCARequest):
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
        "email_sent": False,
    }

    if RESEND_API_KEY and SENDER_EMAIL and DMCA_CONTACT_EMAIL:
        try:
            await asyncio.to_thread(_send_email, record)
            record["email_sent"] = True
        except Exception as e:
            logger.error(f"DMCA email failed to send: {e}")
    else:
        logger.warning("DMCA email not configured — request stored only.")

    await db.dmca_requests.insert_one(dict(record))
    return {"status": "received", "reference_id": record["id"]}
