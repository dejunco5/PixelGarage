"""Resend transactional email. All public senders are best-effort: they never
raise into the request path — a failed send is logged and swallowed so it can't
block registration, a form submit, or a digest tick."""
import asyncio
import logging
import hmac
import hashlib
import base64
import html as _html

import resend

from core.config import RESEND_API_KEY, RESEND_FROM, APP_URL, ADMIN_INBOX, REPLY_TO

logger = logging.getLogger("email")

if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY

BRAND = "#ff7a45"
_UNSUB_SECRET = (RESEND_API_KEY or "pixelgarage").encode("utf-8")

# App social accounts (text links in email footers — icons don't render
# reliably across email clients).
SOCIAL_LINKS = [
    ("Discord", "https://discord.gg/F58Q7HkkB8"),
    ("Instagram", "https://www.instagram.com/pixelgarage_app"),
    ("Reddit", "https://www.reddit.com/user/pixelgarage_app/"),
    ("Bluesky", "https://bsky.app/profile/pixelgarage.bsky.social"),
]
_SOCIAL_HTML = " &nbsp;&middot;&nbsp; ".join(
    f'<a href="{url}" style="color:{BRAND};text-decoration:none;">{name}</a>' for name, url in SOCIAL_LINKS
)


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
        f'<a href="{APP_URL}" style="color:{BRAND};text-decoration:none;">pixelgarage.net</a>'
        f'</div>'
    )
    intro = footer_html or "You are receiving this because you have a PixelGarage account."
    return f"""\
<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#f5f3ef;font-family:Nunito,Segoe UI,Arial,sans-serif;color:#2b2b2b;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f5f3ef;padding:24px 0;">
<tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="width:560px;max-width:92%;background:#ffffff;border:2px solid #e6e2da;border-radius:16px;overflow:hidden;">
<tr><td style="background:{BRAND};padding:16px 28px;">
  <img src="{APP_URL}/logo-header.png" width="34" height="34" alt="" style="vertical-align:middle;border-radius:9px;margin-right:10px;border:0;outline:none;text-decoration:none;" />
  <span style="font-family:Fredoka,Arial,sans-serif;font-size:22px;font-weight:700;color:#ffffff;vertical-align:middle;">PixelGarage</span>
</td></tr>
<tr><td style="padding:28px;">
  <h1 style="margin:0 0 12px;font-family:Fredoka,Arial,sans-serif;font-size:22px;color:#2b2b2b;">{_esc(title)}</h1>
  {body_html}
</td></tr>
<tr><td style="padding:16px 28px;border-top:1px solid #eee;font-size:12px;color:#8a8a8a;line-height:1.5;">
  {intro}
  <div style="margin-top:10px;">Follow along: {_SOCIAL_HTML}</div>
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
                     reply_to: str = None, headers: dict = None) -> bool:
    """Best-effort send. Returns True on success, False otherwise (never raises).
    Reply-To defaults to the support inbox so replies to our no-reply address land somewhere real."""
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
        res = await asyncio.to_thread(resend.Emails.send, params)
        return bool(res and res.get("id"))
    except Exception as e:
        logger.warning("Resend send failed to=%s subject=%r: %s", to, subject, e)
        return False


def fire_email(*args, **kwargs):
    """Fire-and-forget: schedule a send without awaiting (won't block the request)."""
    try:
        asyncio.get_event_loop().create_task(send_email(*args, **kwargs))
    except Exception as e:
        logger.error("could not schedule email: %s", e)


# --- verification --------------------------------------------------------------
async def send_verification_email(to: str, name: str, verify_url: str) -> bool:
    body = f"""
    <p style="font-size:15px;line-height:1.6;">Hi {_esc(name) or 'there'}, welcome to PixelGarage!</p>
    <p style="font-size:15px;line-height:1.6;">Please confirm your email to activate your account and start turning
    real vehicles into collectible pixel-art sprites.</p>
    <p style="margin:24px 0;">{_btn(verify_url, 'Verify my email')}</p>
    <p style="font-size:13px;color:#8a8a8a;line-height:1.6;">This link expires in 24 hours. If the button doesn't work,
    paste this into your browser:<br><a href="{verify_url}" style="color:{BRAND};word-break:break-all;">{_esc(verify_url)}</a></p>
    <p style="font-size:13px;color:#8a8a8a;">If you didn't create a PixelGarage account, you can ignore this email.</p>
    """
    text = f"Welcome to PixelGarage! Verify your email: {verify_url}\n(This link expires in 24 hours.)"
    return await send_email(to, "Verify your PixelGarage email", _shell("Verify your email", body, unsub_url=_unsub_url(to)), text=text)


async def send_password_reset_email(to: str, name: str, reset_url: str) -> bool:
    body = f"""
    <p style="font-size:15px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:15px;line-height:1.6;">We got a request to reset your PixelGarage password. Tap the button below
    to choose a new one.</p>
    <p style="margin:24px 0;">{_btn(reset_url, 'Reset my password')}</p>
    <p style="font-size:13px;color:#8a8a8a;line-height:1.6;">This link expires in 1 hour and can be used once. If the button
    doesn't work, paste this into your browser:<br><a href="{reset_url}" style="color:{BRAND};word-break:break-all;">{_esc(reset_url)}</a></p>
    <p style="font-size:13px;color:#8a8a8a;">If you didn't request this, you can safely ignore this email — your password
    won't change.</p>
    """
    text = f"Reset your PixelGarage password: {reset_url}\n(This link expires in 1 hour.)"
    return await send_email(to, "Reset your PixelGarage password", _shell("Reset your password", body, unsub_url=_unsub_url(to)), text=text)


async def send_welcome_email(to: str, name: str) -> bool:
    body = f"""
    <p style="font-size:15px;line-height:1.6;">Welcome aboard, {_esc(name) or 'driver'}! Your garage is ready. 🚗</p>
    <p style="font-size:15px;line-height:1.6;">Here's how to get your first pixel-art sprite in under a minute:</p>
    <table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:14px 0;">
      <tr><td style="padding:8px 0;font-size:15px;line-height:1.5;"><b>1. Snap or upload a car.</b> Any angle works — a clear side-on shot looks best.</td></tr>
      <tr><td style="padding:8px 0;font-size:15px;line-height:1.5;"><b>2. Let PixelGarage identify it</b> and render a clean, cell-shaded sprite.</td></tr>
      <tr><td style="padding:8px 0;font-size:15px;line-height:1.5;"><b>3. Pick a background</b> and add it to your collection.</td></tr>
    </table>
    <p style="font-size:15px;line-height:1.6;">Tip: real, well-lit vehicles get the sharpest sprites. Spot something rare in the wild? Scan it!</p>
    <p style="margin:24px 0;">{_btn(APP_URL, 'Scan my first car')}</p>
    """
    text = f"Welcome to PixelGarage! Scan your first car: {APP_URL}"
    return await send_email(to, "Welcome to PixelGarage — scan your first car 🚗", _shell("Welcome to PixelGarage!", body, unsub_url=_unsub_url(to)))


async def send_account_exists_email(to: str, name: str, is_google: bool) -> bool:
    """Sent (instead of a verification link) when someone tries to sign up with
    an email that already has an account. Lets us keep the sign-up response
    generic (anti-enumeration) while still helping the real owner sign in."""
    if is_google:
        how = ("You already have a PixelGarage account linked to Google. "
               "Just tap <b>Continue with Google</b> to sign in — no password needed.")
    else:
        how = ("You already have a PixelGarage account. You can sign in with your password below, "
               "or use <b>Forgot password?</b> on the sign-in screen if you've forgotten it.")
    body = f"""
    <p style="font-size:15px;line-height:1.6;">Hi {_esc(name) or 'there'},</p>
    <p style="font-size:15px;line-height:1.6;">Someone (hopefully you!) just tried to sign up for PixelGarage
    with this email address — but you already have an account.</p>
    <p style="font-size:15px;line-height:1.6;">{how}</p>
    <p style="margin:24px 0;">{_btn(APP_URL + '/login', 'Sign in')}</p>
    <p style="font-size:13px;color:#8a8a8a;">If this wasn't you, you can safely ignore this email — nothing has changed.</p>
    """
    text = f"You already have a PixelGarage account. Sign in: {APP_URL}/login"
    return await send_email(to, "You already have a PixelGarage account", _shell("You already have an account", body), text=text)


async def send_new_device_alert(to: str, name: str, when: str, ip: str, location, device_desc: str, action_url: str) -> bool:
    """Heads-up email for a sign-in from a new (unrecognised) device."""
    rows = _rows([
        ("When", when),
        ("Device", device_desc),
        ("Location", location),
        ("IP address", ip),
    ])
    body = f"""
    <p style="font-size:15px;line-height:1.6;">Hi {_esc(name) or 'there'}, we noticed a new sign-in to your PixelGarage account:</p>
    <div style="margin:14px 0;padding:12px 14px;background:#faf8f4;border:1px solid #eee;border-radius:10px;">{rows}</div>
    <p style="font-size:15px;line-height:1.6;">If this was you, you're all set — no action needed.</p>
    <p style="font-size:15px;line-height:1.6;"><b>Don't recognise this?</b> Secure your account below. We'll sign you out
    everywhere and email you a link to set a new password.</p>
    <p style="margin:24px 0;">{_btn(action_url, "That wasn't me")}</p>
    <p style="font-size:13px;color:#8a8a8a;line-height:1.6;">If the button doesn't work, paste this into your browser:<br>
    <a href="{action_url}" style="color:{BRAND};word-break:break-all;">{_esc(action_url)}</a></p>
    """
    text = (f"New sign-in to your PixelGarage account.\nWhen: {when}\nDevice: {device_desc}\n"
            f"Location: {location or 'unknown'}\nIP: {ip}\n\nDidn't recognise this? Secure your account: {action_url}")
    return await send_email(to, "New sign-in to your PixelGarage account", _shell("New sign-in detected", body), text=text)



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


def fire_admin_forward(kind: str, pairs, reply_to: str = None):
    """Forward a support/bug/DMCA/report submission to the admin inbox."""
    from core.config import ADMIN_INBOX
    title = f"New {kind}"
    body = f"<p style='font-size:14px;color:#555;'>A new {_esc(kind)} was submitted on PixelGarage:</p>{_rows(pairs)}"
    fire_email(ADMIN_INBOX, f"[PixelGarage] {title}", _shell(title, body), reply_to=reply_to)


# --- notification digest -------------------------------------------------------
def build_digest_html(name: str, cadence: str, items, email: str) -> str:
    lis = []
    for n in items:
        title = _esc(n.get("title") or "")
        body = _esc(n.get("body") or "")
        lis.append(
            f'<tr><td style="padding:10px 0;border-bottom:1px solid #f0eee9;">'
            f'<div style="font-family:Fredoka,Arial,sans-serif;font-weight:700;font-size:15px;">{title}</div>'
            f'<div style="font-size:14px;color:#555;line-height:1.5;">{body}</div></td></tr>'
        )
    label = "today" if cadence == "daily" else "this week"
    body_html = f"""
    <p style="font-size:15px;line-height:1.6;">Hi {_esc(name) or 'there'}, here's what happened in your garage {label}:</p>
    <table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;margin:12px 0;">{''.join(lis)}</table>
    <p style="margin:20px 0;">{_btn(APP_URL, 'Open PixelGarage')}</p>
    """
    footer = (f'You get {_esc(cadence)} digests from PixelGarage. '
              f'<a href="{APP_URL}/settings" style="color:{BRAND};">Manage email preferences</a>.')
    return _shell(f"Your {cadence} digest", body_html, footer_html=footer, unsub_url=_unsub_url(email))
