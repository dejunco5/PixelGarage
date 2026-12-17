"""Resend transactional email. All public senders are best-effort: they never
raise into the request path — a failed send is logged and swallowed so it can't
block registration, a form submit, or a digest tick."""
import asyncio
import logging
import os
import hmac
import hashlib
import base64
import html as _html
from datetime import datetime, timezone, timedelta

import resend

from services import usage_limits
from core.config import (RESEND_API_KEY, RESEND_FROM, APP_URL, ADMIN_INBOX, REPLY_TO, SIGNING_SECRET,
                         IS_LOCAL_DEV, BOOTSTRAP_ADMIN_EMAIL)

logger = logging.getLogger("email")

# Preview only: real mail goes just to @resend.dev test addresses, this allowlist and the admin inbox.
PREVIEW_ALLOWLIST = {
    a.strip().lower()
    for a in f"{os.environ.get('PREVIEW_EMAIL_ALLOWLIST') or BOOTSTRAP_ADMIN_EMAIL},{ADMIN_INBOX or ''}".split(",")
    if a.strip()
}


def _preview_allowed(recipients) -> list:
    out = []
    for r in recipients:
        addr = str(r or "").strip().lower()
        if addr.endswith("@resend.dev") or addr in PREVIEW_ALLOWLIST:
            out.append(r)
    return out


async def _record_suppressed(to, subject: str, doc_id=None):
    from core.db import db
    logger.info("preview: email suppressed (not on allowlist): %s", subject)
    now = datetime.now(timezone.utc)
    fields = {"status": "suppressed", "suppressed_at": now, "html": None, "text": None,
              "purge_at": now + timedelta(days=3)}
    try:
        if doc_id is not None:
            await db.email_outbox.update_one({"_id": doc_id}, {"$set": fields})
        else:
            await db.email_outbox.insert_one({"to": to, "subject": subject, "created_at": now, **fields})
    except Exception as e:
        logger.warning("could not record suppressed email: %s", e)

if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY

BRAND = "#ff7a45"
_UNSUB_SECRET = SIGNING_SECRET.encode("utf-8")

LOGO_URL = f"{APP_URL}/logo-header.png"

# App social accounts (text links in email footers — icons don't render
# reliably across email clients).
SOCIAL_LINKS = []
_SOCIAL_HTML = " &nbsp;&middot;&nbsp; ".join(
    f'<a href="{url}" style="color:{BRAND};text-decoration:none;">{name}</a>' for name, url in SOCIAL_LINKS
)
_SOCIAL_FOOTER = f'<div style="margin-top:10px;">Follow along: {_SOCIAL_HTML}</div>' if SOCIAL_LINKS else ""


def _unsub_token(email: str) -> str:
    email = (email or "").lower().strip()
    sig = hmac.new(_UNSUB_SECRET, email.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return base64.urlsafe_b64encode(f"{email}|{sig}".encode("utf-8")).decode("utf-8").rstrip("=")


def verify_unsub_token(token: str):
    """Return the email if the token is valid, else None."""
    try:
        pad = token + "=" * (-len(token) % 4)
        raw = base64.urlsafe_b64decode(pad.encode("utf-8")).decode("utf-8")
        email, sig = raw.rsplit("|", 1)
        expected = hmac.new(_UNSUB_SECRET, email.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
        return email if hmac.compare_digest(sig, expected) else None
    except Exception:
        return None


def _unsub_url(email: str) -> str:
    return f"{APP_URL}/api/email/unsubscribe?token={_unsub_token(email)}"


def unsub_headers(email: str) -> dict:
    """RFC 8058 one-click unsubscribe headers. Mail clients that honour these
    POST to the URL (no user GET-prefetch), so the GET link stays non-mutating."""
    return {
        "List-Unsubscribe": f"<{_unsub_url(email)}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def _esc(s) -> str:
    return _html.escape(str(s or ""))


def _shell(title: str, body_html: str, footer_html: str = "", unsub_url: str = None) -> str:
    """Wrap content in a simple, email-client-safe (inline CSS, table) layout."""
    links = (
        f'<div style="margin-top:10px;">'
        f'<a href="{APP_URL}/privacy" style="color:#8a8a8a;text-decoration:underline;">Privacy</a>'
        f' &nbsp;&middot;&nbsp; '
        f'<a href="{unsub_url or (APP_URL + "/settings")}" style="color:#8a8a8a;text-decoration:underline;">Unsubscribe</a>'
        f' &nbsp;&middot;&nbsp; '
        f'<a href="{APP_URL}" style="color:{BRAND};text-decoration:none;">{APP_URL.split("://", 1)[-1]}</a>'
        f'</div>'
    )
    intro = footer_html or "You are receiving this because you have an Art Garage account."
    return f"""\
<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#f5f3ef;font-family:Nunito,Segoe UI,Arial,sans-serif;color:#2b2b2b;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f5f3ef;padding:24px 0;">
<tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="width:560px;max-width:92%;background:#ffffff;border:2px solid #e6e2da;border-radius:16px;overflow:hidden;">
<tr><td style="background:{BRAND};padding:16px 28px;">
  <img src="{LOGO_URL}" width="34" height="34" alt="" style="vertical-align:middle;border-radius:9px;margin-right:10px;border:0;outline:none;text-decoration:none;" />
  <span style="font-family:Fredoka,Arial,sans-serif;font-size:22px;font-weight:700;color:#ffffff;vertical-align:middle;">Art Garage</span>
</td></tr>
<tr><td style="padding:28px;">
  <h1 style="margin:0 0 12px;font-family:Fredoka,Arial,sans-serif;font-size:22px;color:#2b2b2b;">{_esc(title)}</h1>
  {body_html}
</td></tr>
<tr><td style="padding:16px 28px;border-top:1px solid #eee;font-size:12px;color:#8a8a8a;line-height:1.5;">
  {intro}
  {_SOCIAL_FOOTER}
  {links}
</td></tr>
</table>
</td></tr>
</table>
</body></html>"""


def _btn(href: str, label: str) -> str:
    return (
        f'<a href="{href}" style="display:inline-block;background:{BRAND};color:#fff;'
        f'text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;'
        f'padding:12px 24px;border-radius:10px;">{_esc(label)}</a>'
    )


async def send_email(to, subject: str, html: str, text: str = None,
                     reply_to: str = None, headers: dict = None, idempotency_key: str = None) -> bool:
    """Best-effort send. Returns True on success, False otherwise (never raises).
    Reply-To defaults to the support inbox so replies to our no-reply address land somewhere real."""
    if IS_LOCAL_DEV:
        allowed = _preview_allowed(to if isinstance(to, (list, tuple)) else [to])
        if not allowed:
            await _record_suppressed(to, subject)
            return True
        to = allowed
    if not RESEND_API_KEY:
        logger.warning("RESEND_API_KEY not set — skipping email to %s (%s)", to, subject)
        return False
    params = {
        "from": RESEND_FROM,
        "to": [to] if isinstance(to, str) else list(to),
        "subject": subject,
        "html": html,
        "reply_to": reply_to or REPLY_TO,
    }
    if text:
        params["text"] = text
    if headers:
        params["headers"] = headers
    try:
        # Hard timeout so a stalled (half-open) connection can't block the
        # sequential outbox worker indefinitely — it fails here and re-queues.
        # Idempotency key: a retry after a timed-out-but-delivered send can't email twice.
        options = {"idempotency_key": idempotency_key} if idempotency_key else None
        res = await asyncio.wait_for(asyncio.to_thread(resend.Emails.send, params, options), timeout=20)
        usage_limits.note_resend((res or {}).get("http_headers"))
        return bool(res and res.get("id"))
    except Exception as e:
        usage_limits.note_resend(getattr(e, "headers", None), getattr(e, "code", None),
                                 getattr(e, "error_type", None))
        logger.warning("Resend send failed to=%s subject=%r: %s", to, subject, e)
        return False


def fire_email(*args, **kwargs):
    """Fire-and-forget: enqueue to the durable outbox (survives worker restart)."""
    try:
        asyncio.get_event_loop().create_task(enqueue_email(*args, **kwargs))
    except Exception as e:
        logger.error("could not enqueue email: %s", e)


# --- durable outbox ------------------------------------------------------------
# Outbound mail is persisted to `email_outbox` and delivered by a background
# worker with retries + exponential backoff, so a worker restart never drops a
# verification/reset/welcome/alert email. Each doc is claimed atomically, so
# delivery is safe (no double-send) across multiple workers/replicas.
# Reserved domains (RFC 2606/6761) can never receive mail; test accounts use them.
_RESERVED_DOMAINS = ("example.com", "example.org", "example.net")
_RESERVED_TLDS = (".test", ".example", ".invalid", ".localhost")


def _undeliverable(addr) -> bool:
    domain = str(addr or "").rsplit("@", 1)[-1].strip().lower().rstrip(">")
    return domain in _RESERVED_DOMAINS or domain.endswith(_RESERVED_TLDS) or domain == "localhost"


async def enqueue_email(to, subject: str, html: str, text: str = None,
                        reply_to: str = None, headers: dict = None,
                        max_attempts: int = 6, expires_in_sec: int = None) -> bool:
    from core.db import db
    recipients = to if isinstance(to, (list, tuple)) else [to]
    if recipients and all(_undeliverable(r) for r in recipients):
        # Skip test-account mail: Resend rejects it, which would read as a provider failure.
        logger.info("skipping email to reserved test domain: %s", subject)
        return True
    if IS_LOCAL_DEV:
        allowed = _preview_allowed(recipients)
        if not allowed:
            await _record_suppressed(to, subject)
            return True
        to = allowed if isinstance(to, (list, tuple)) else allowed[0]
    now = datetime.now(timezone.utc)
    try:
        await db.email_outbox.insert_one({
            "to": to, "subject": subject, "html": html, "text": text,
            "reply_to": reply_to, "headers": headers,
            "status": "queued", "attempts": 0, "max_attempts": max_attempts,
            "next_attempt_ts": now, "created_at": now,
            "expires_at": now + timedelta(seconds=expires_in_sec) if expires_in_sec else None,
        })
        return True
    except Exception as e:
        logger.error("enqueue_email failed (to=%s subj=%r): %s", to, subject, e)
        # Last-ditch direct send so a queue-write failure never silently drops mail.
        return await send_email(to, subject, html, text=text, reply_to=reply_to, headers=headers)


async def _deliver_outbox_doc(doc):
    from core.db import db
    now = datetime.now(timezone.utc)
    exp = doc.get("expires_at")
    if exp is not None:
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if now >= exp:
            # Its link has already expired; sending now would only frustrate the recipient.
            await db.email_outbox.update_one(
                {"_id": doc["_id"]},
                {"$set": {"status": "expired", "expired_at": now, "purge_at": now + timedelta(days=3)}},
            )
            return
    # Re-read right before sending: an account erasure may have blanked this message meanwhile.
    live = await db.email_outbox.find_one({"_id": doc["_id"]}, {"status": 1, "html": 1})
    if not live or live.get("status") == "erased" or not live.get("html"):
        return
    if IS_LOCAL_DEV and not _preview_allowed(doc["to"] if isinstance(doc["to"], list) else [doc["to"]]):
        await _record_suppressed(doc["to"], doc["subject"], doc_id=doc["_id"])
        return
    ok = await send_email(doc["to"], doc["subject"], doc["html"],
                          text=doc.get("text"), reply_to=doc.get("reply_to"),
                          headers=doc.get("headers"), idempotency_key=f"outbox-{doc['_id']}")
    if ok:
        await db.email_outbox.update_one(
            {"_id": doc["_id"]},
            {"$set": {"status": "sent", "sent_at": now, "purge_at": now + timedelta(days=3)}},
        )
        return
    attempts = doc.get("attempts", 0) + 1
    if attempts >= doc.get("max_attempts", 6):
        await db.email_outbox.update_one(
            {"_id": doc["_id"]},
            {"$set": {"status": "failed", "attempts": attempts,
                      "failed_at": now, "purge_at": now + timedelta(days=3)}},
        )
        try:
            from services.ops_alerts import alert
            await alert("Email permanently failed after retries",
                        {"to": doc.get("to"), "subject": doc.get("subject")},
                        throttle_key="email_failed", throttle_sec=1800)
        except Exception:
            pass
        return
    backoff_min = min(2 ** (attempts - 1), 60)  # 1,2,4,8,16,32.. capped at 60m
    await db.email_outbox.update_one(
        {"_id": doc["_id"]},
        {"$set": {"status": "queued", "attempts": attempts,
                  "next_attempt_ts": now + timedelta(minutes=backoff_min),
                  "last_error_at": now}},
    )


async def _email_worker_loop():
    from core.db import db
    from pymongo import ReturnDocument
    while True:
        try:
            # Requeue mail whose worker died mid-send (stale 'sending' lease).
            stale = datetime.now(timezone.utc) - timedelta(minutes=5)
            await db.email_outbox.update_many(
                {"status": "sending", "lease_ts": {"$lt": stale}},
                {"$set": {"status": "queued"}},
            )
            # Keep finished rows (history) but drop their bulky bodies once past purge_at.
            await db.email_outbox.update_many(
                {"purge_at": {"$lte": datetime.now(timezone.utc)}, "html": {"$exists": True}},
                {"$unset": {"html": "", "text": ""}, "$set": {"purged": True}},
            )
            while True:
                now = datetime.now(timezone.utc)
                doc = await db.email_outbox.find_one_and_update(
                    {"status": "queued", "next_attempt_ts": {"$lte": now}},
                    {"$set": {"status": "sending", "lease_ts": now}},
                    sort=[("next_attempt_ts", 1)],
                    return_document=ReturnDocument.AFTER,
                )
                if not doc:
                    break
                await _deliver_outbox_doc(doc)
        except Exception as e:
            logger.error("email worker loop error: %s", e)
        await asyncio.sleep(5)


_email_worker_task = None


def start_email_worker():
    global _email_worker_task
    if _email_worker_task is None or _email_worker_task.done():
        _email_worker_task = asyncio.create_task(_email_worker_loop())
        logger.info("email outbox worker started")


def stop_email_worker():
    global _email_worker_task
    if _email_worker_task is not None and not _email_worker_task.done():
        _email_worker_task.cancel()
        _email_worker_task = None


# --- verification --------------------------------------------------------------
async def send_verification_email(to: str, name: str, verify_url: str) -> bool:
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'}, welcome to Art Garage!</p>
    <p style="font-size:14px;line-height:1.6;">Please confirm your email to activate your account and start turning
    real vehicles into collectible artworks.</p>
    <p style="margin:24px 0;">{_btn(verify_url, 'Verify my email')}</p>
    <p style="font-size:12px;color:#8a8a8a;line-height:1.6;">This link expires in 24 hours. If the button doesn't work,
    paste this into your browser:<br><a href="{verify_url}" style="color:{BRAND};word-break:break-all;">{_esc(verify_url)}</a></p>
    <p style="font-size:12px;color:#8a8a8a;">If you didn't create an Art Garage account, you can ignore this email.</p>
    """
    text = f"Welcome to Art Garage! Verify your email: {verify_url}\n(This link expires in 24 hours.)"
    return await enqueue_email(to, "Verify your Art Garage email", _shell("Verify your email", body, unsub_url=_unsub_url(to)), text=text, expires_in_sec=24 * 3600)


async def send_email_change_confirm(to: str, name: str, confirm_url: str) -> bool:
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:14px;line-height:1.6;">You asked to change your Art Garage email to this address. Tap the button
    below to confirm. Until you do, your account keeps using your current email.</p>
    <p style="margin:24px 0;">{_btn(confirm_url, 'Confirm new email')}</p>
    <p style="font-size:12px;color:#8a8a8a;line-height:1.6;">This link expires in 24 hours. If the button doesn't work,
    paste this into your browser:<br><a href="{confirm_url}" style="color:{BRAND};word-break:break-all;">{_esc(confirm_url)}</a></p>
    <p style="font-size:12px;color:#8a8a8a;">If you didn't request this, ignore this email and nothing will change.</p>
    """
    text = f"Confirm your new Art Garage email: {confirm_url}\n(This link expires in 24 hours.)"
    return await enqueue_email(to, "Confirm your new Art Garage email", _shell("Confirm your new email", body), text=text, expires_in_sec=24 * 3600)


async def send_email_change_notice(to: str, name: str, new_email: str, cancel_url: str) -> bool:
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:14px;line-height:1.6;">Someone asked to change your Art Garage account email to
    <strong>{_esc(new_email)}</strong>. Nothing changes unless that address is confirmed within 24 hours.</p>
    <p style="font-size:14px;line-height:1.6;">If this wasn't you, cancel it now and change your password:</p>
    <p style="margin:24px 0;">{_btn(cancel_url, "This wasn't me, cancel it")}</p>
    <p style="font-size:12px;color:#8a8a8a;">If you made this request, you can ignore this email.</p>
    """
    text = f"An email change to {new_email} was requested on your Art Garage account. Not you? Cancel: {cancel_url}"
    return await enqueue_email(to, "Your Art Garage email change request", _shell("Email change requested", body), text=text, expires_in_sec=24 * 3600)


async def send_email_changed_notice(to: str, name: str, new_email: str) -> bool:
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:14px;line-height:1.6;">Your Art Garage account email was changed to <strong>{_esc(new_email)}</strong>.
    This address will no longer receive account emails.</p>
    <p style="font-size:12px;color:#8a8a8a;">If this wasn't you, reply to this email right away and we'll help you secure your account.</p>
    """
    text = f"Your Art Garage account email was changed to {new_email}. Not you? Reply to this email."
    return await enqueue_email(to, "Your Art Garage email was changed", _shell("Email changed", body), text=text)


async def send_password_reset_email(to: str, name: str, reset_url: str) -> bool:
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:14px;line-height:1.6;">We got a request to reset your Art Garage password. Tap the button below
    to choose a new one.</p>
    <p style="margin:24px 0;">{_btn(reset_url, 'Reset my password')}</p>
    <p style="font-size:12px;color:#8a8a8a;line-height:1.6;">This link expires in 1 hour and can be used once. If the button
    doesn't work, paste this into your browser:<br><a href="{reset_url}" style="color:{BRAND};word-break:break-all;">{_esc(reset_url)}</a></p>
    <p style="font-size:12px;color:#8a8a8a;">If you didn't request this, you can safely ignore this email — your password
    won't change.</p>
    """
    text = f"Reset your Art Garage password: {reset_url}\n(This link expires in 1 hour.)"
    return await enqueue_email(to, "Reset your Art Garage password", _shell("Reset your password", body, unsub_url=_unsub_url(to)), text=text, expires_in_sec=3600)


async def send_welcome_email(to: str, name: str) -> bool:
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Welcome aboard, {_esc(name) or 'driver'}! Your garage is ready. 🚗</p>
    <p style="font-size:14px;line-height:1.6;">Here's how to get your first artwork in under a minute:</p>
    <table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:14px 0;">
      <tr><td style="padding:8px 0;font-size:14px;line-height:1.5;"><b>1. Snap or upload a car.</b> Any angle works — a clear side-on shot looks best.</td></tr>
      <tr><td style="padding:8px 0;font-size:14px;line-height:1.5;"><b>2. Let Art Garage identify it</b> and render a clean, piece of artwork.</td></tr>
      <tr><td style="padding:8px 0;font-size:14px;line-height:1.5;"><b>3. Pick a background</b> and add it to your collection.</td></tr>
    </table>
    <p style="font-size:14px;line-height:1.6;">Tip: real, well-lit vehicles get the sharpest sprites. Spot something rare in the wild? Scan it!</p>
    <p style="margin:24px 0;">{_btn(APP_URL, 'Capture my first vehicle')}</p>
    """
    text = f"Welcome to Art Garage! Capture your first vehicle: {APP_URL}"
    return await enqueue_email(to, "Welcome to Art Garage — capture your first vehicle 🚗", _shell("Welcome to Art Garage!", body, unsub_url=_unsub_url(to)), text=text)


async def send_account_exists_email(to: str, name: str, is_google: bool) -> bool:
    """Sent (instead of a verification link) when someone tries to sign up with
    an email that already has an account. Lets us keep the sign-up response
    generic (anti-enumeration) while still helping the real owner sign in."""
    if is_google:
        how = ("You already have an Art Garage account that was set up with Google sign-in, "
               "which we no longer support. Use <b>Forgot password?</b> on the sign-in screen "
               "to set a password and get back in.")
    else:
        how = ("You already have an Art Garage account. You can sign in with your password below, "
               "or use <b>Forgot password?</b> on the sign-in screen if you've forgotten it.")
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:14px;line-height:1.6;">Someone (hopefully you!) just tried to sign up for Art Garage
    with this email address — but you already have an account.</p>
    <p style="font-size:14px;line-height:1.6;">{how}</p>
    <p style="margin:24px 0;">{_btn(APP_URL + '/login', 'Sign in')}</p>
    <p style="font-size:12px;color:#8a8a8a;">If this wasn't you, you can safely ignore this email — nothing has changed.</p>
    """
    text = f"You already have an Art Garage account. Sign in: {APP_URL}/login"
    return await enqueue_email(to, "You already have an Art Garage account", _shell("You already have an account", body), text=text)


async def send_new_device_alert(to: str, name: str, when: str, ip: str, location, device_desc: str, action_url: str) -> bool:
    """Heads-up email for a sign-in from a new (unrecognised) device."""
    rows = _rows([
        ("When", when),
        ("Device", device_desc),
        ("Location", location),
        ("IP address", ip),
    ])
    body = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'}, we noticed a new sign-in to your Art Garage account:</p>
    <div style="margin:14px 0;padding:12px 14px;background:#faf8f4;border:1px solid #eee;border-radius:10px;">{rows}</div>
    <p style="font-size:14px;line-height:1.6;">If this was you, you're all set — no action needed.</p>
    <p style="font-size:14px;line-height:1.6;"><b>Don't recognise this?</b> Secure your account below. We'll sign you out
    everywhere and email you a link to set a new password.</p>
    <p style="margin:24px 0;">{_btn(action_url, "That wasn't me")}</p>
    <p style="font-size:12px;color:#8a8a8a;line-height:1.6;">If the button doesn't work, paste this into your browser:<br>
    <a href="{action_url}" style="color:{BRAND};word-break:break-all;">{_esc(action_url)}</a></p>
    """
    text = (f"New sign-in to your Art Garage account.\nWhen: {when}\nDevice: {device_desc}\n"
            f"Location: {location or 'unknown'}\nIP: {ip}\n\nDidn't recognise this? Secure your account: {action_url}")
    return await enqueue_email(to, "New sign-in to your Art Garage account", _shell("New sign-in detected", body), text=text)



# --- admin forwarding ----------------------------------------------------------
def _rows(pairs) -> str:
    out = []
    for k, v in pairs:
        if v is None or v == "":
            continue
        out.append(
            f'<tr><td style="padding:6px 10px;font-weight:700;vertical-align:top;white-space:nowrap;">{_esc(k)}</td>'
            f'<td style="padding:6px 10px;white-space:pre-wrap;">{_esc(v)}</td></tr>'
        )
    return "<table role='presentation' cellpadding='0' cellspacing='0' style='width:100%;font-size:14px;'>" + "".join(out) + "</table>"


async def admin_forward(kind: str, pairs, reply_to: str = None):
    """Queue a support/bug/DMCA/report forward to the admin inbox (durable once this returns)."""
    title = f"New {kind}"
    body = f"<p style='font-size:14px;color:#555;'>A new {_esc(kind)} was submitted on Art Garage:</p>{_rows(pairs)}"
    if not await enqueue_email(ADMIN_INBOX, f"[Art Garage] {title}", _shell(title, body), reply_to=reply_to):
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="We couldn't send your message right now. Please try again in a moment.")


# --- notification digest -------------------------------------------------------
def build_digest_html(name: str, cadence: str, items, email: str) -> str:
    lis = []
    for n in items:
        title = _esc(n.get("title") or "")
        body = _esc(n.get("body") or "")
        lis.append(
            f'<tr><td style="padding:10px 0;border-bottom:1px solid #f0eee9;">'
            f'<div style="font-family:Fredoka,Arial,sans-serif;font-weight:700;font-size:14px;">{title}</div>'
            f'<div style="font-size:14px;color:#555;line-height:1.5;">{body}</div></td></tr>'
        )
    label = "today" if cadence == "daily" else "this week"
    body_html = f"""
    <p style="font-size:14px;line-height:1.6;">Hi {_esc(name) or 'there'}, here's what happened in your garage {label}:</p>
    <table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:12px 0;">{''.join(lis)}</table>
    <p style="margin:20px 0;">{_btn(APP_URL, 'Open Art Garage')}</p>
    """
    footer = (f'You get {_esc(cadence)} digests from Art Garage. '
              f'<a href="{APP_URL}/settings" style="color:{BRAND};">Manage email preferences</a>.')
    return _shell(f"Your {cadence} digest", body_html, footer_html=footer, unsub_url=_unsub_url(email))
