"""Weekly service-health section (Phase 9) for the combined Monday "Weekly health update" email."""
from datetime import datetime, timedelta, timezone
from html import escape as _esc

SERVICES = [  # (label in the email, integration name used by the heartbeat's ops_events)
    ("Database", "MongoDB"),
    ("Object storage", "Object storage"),
    ("Cache (Redis)", "Redis"),
    ("Email (Resend)", "Resend email"),
    ("Content checks (OpenAI moderation)", "OpenAI moderation"),
]
WINDOW = timedelta(days=7)
LOOKBACK = timedelta(days=30)  # ops_events retention; finds outages that began before the window


def _kind(ev):
    subj, st = ev.get("subject") or "", (ev.get("detail") or {}).get("status")
    if subj.startswith("Integration recovered:"):
        return "up"
    if st == "down" or subj.startswith("Integration DOWN:"):
        return "down"
    return None


def _aware(d):
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d


def outages(events, start, end):
    """DOWN→recovered pairs (repeat DOWN alerts while down extend the same outage), clipped to [start, end].
    Returns (list of (from, to|None), down_since|None)."""
    out, cur = [], None
    for ev in sorted(events, key=lambda e: _aware(e["created_at"])):
        at, k = _aware(ev["created_at"]), _kind(ev)
        if k == "down" and cur is None:
            cur = at
        elif k == "up" and cur is not None:
            out.append((cur, at))
            cur = None
    if cur is not None:
        out.append((cur, None))
    clipped = [(max(a, start), b) for a, b in out if (b is None or b > start) and a < end]
    return clipped, (cur if cur is not None else None)


def fmt_duration(td) -> str:
    mins = int(round(td.total_seconds() / 60))
    h, m = divmod(mins, 60)
    return f"{h}h {m}m" if h and m else f"{h}h" if h else f"{m}m"


async def service_health(now=None) -> list[dict]:
    from core.db import db
    now = now or datetime.now(timezone.utc)
    start = now - WINDOW
    names = [n for _, n in SERVICES]
    events = await db.ops_events.find(
        {"created_at": {"$gte": start - LOOKBACK, "$lte": now}, "detail.integration": {"$in": names}},
        {"_id": 0, "subject": 1, "detail": 1, "created_at": 1}).to_list(5000)
    rows = []
    for label, name in SERVICES:
        mine = [e for e in events if (e.get("detail") or {}).get("integration") == name]
        spans, down_since = outages(mine, start, now)
        total = sum(((b or now) - a for a, b in spans), timedelta())
        n = len(spans)
        rows.append({"label": label, "name": name, "outages": n, "downtime": total,
                     "down_since": down_since,
                     "text": "Healthy all week" if not n else
                     f"{n} outage{'s' if n != 1 else ''}, total downtime {fmt_duration(total)}"})
    return rows


async def usage_snapshot() -> dict:
    """Phase 7/7b usage levels from stored readings (refreshes OpenAI only if the stored one is > 1 h old)."""
    from services.usage_limits import usage_status, refresh_openai_usage
    try:
        await refresh_openai_usage()
    except Exception:
        pass
    try:
        from routes.admin import admin_storage
        storage = await admin_storage({})
    except Exception:
        storage = None
    return await usage_status(storage)


def _fmt_when(iso):
    if not iso:
        return ""
    return datetime.fromisoformat(iso).strftime("%b %-d, %H:%M UTC")


def _usage_line(row):
    if row.get("percent") is not None and not row.get("windows"):
        return f"{row['percent']}% used"
    if row.get("no_data"):
        return "No data yet" + (" (admin key missing/invalid)" if row.get("admin_key") in ("missing", "invalid") else "")
    parts = []
    for w in row["windows"]:
        used = f"{w['used']:,}" + (f" of {w['limit']:,}" if w.get("limit") else "")
        pct = f"{w['percent']}%" if w.get("percent") is not None else "used"
        parts.append(f"{w['window']}: {pct} ({used}) · resets {_fmt_when(w.get('reset_at'))}")
    if row.get("last_429"):
        parts.append(f"429 {row['last_429']['type']} in the last hour")
    return "; ".join(parts) or "No data yet"


def count_issues(health, usage) -> int:
    return sum(1 for r in health if r["outages"]) + len(usage.get("warnings") or [])


def subject_for(issues: int) -> str:
    return ("Art Garage weekly health: all healthy" if not issues
            else f"Art Garage weekly health: {issues} issue{'s' if issues != 1 else ''}")


_COLOR = {"ok": "#2e7d43", "warning": "#8a6d1f", "critical": "#b23b2e"}


def health_section_html(health, usage) -> str:
    parts = ['<h2 style="font-family:Fredoka,Arial,sans-serif;font-size:18px;margin:0 0 10px;">Service health '
             '<span style="color:#8a8a8a;font-size:13px;">(past 7 days)</span></h2>']
    for r in (r for r in health if r["down_since"]):
        parts.append(
            '<div style="background:#fdecea;border:1px solid #f5c6c0;border-radius:10px;padding:12px 16px;'
            'margin:0 0 12px;color:#b23b2e;font-weight:700;">'
            f'&#9888; {_esc(r["label"])}: Down now (since {_esc(r["down_since"].strftime("%b %-d, %H:%M UTC"))})</div>')
    rows = ""
    for r in health:
        color = "#2e7d43" if not r["outages"] else "#b23b2e"
        rows += (f'<tr><td style="padding:6px 8px;border-bottom:1px solid #eee;">{_esc(r["label"])}</td>'
                 f'<td style="padding:6px 8px;border-bottom:1px solid #eee;color:{color};font-weight:600;">'
                 f'{"&#10003; " if not r["outages"] else ""}{_esc(r["text"])}</td></tr>')
    parts.append(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;'
                 f'margin:0 0 16px;">{rows}</table>')
    parts.append('<h2 style="font-family:Fredoka,Arial,sans-serif;font-size:16px;margin:18px 0 8px;">Usage limits &amp; space</h2>')
    rows = ""
    for row in usage.get("rows") or []:
        color = _COLOR.get(row.get("level") or "ok", "#2e7d43")
        rows += (f'<tr><td style="padding:6px 8px;border-bottom:1px solid #eee;">{_esc(row["name"])}</td>'
                 f'<td style="padding:6px 8px;border-bottom:1px solid #eee;color:{color};">{_esc(_usage_line(row))}</td></tr>')
    parts.append(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;">{rows}</table>')
    for w in usage.get("warnings") or []:
        title = "Limit reached" if w["level"] == "critical" else ("Unusual spike" if w.get("kind") == "spike" else "Approaching limit")
        detail = " · ".join(x for x in (f"{w['percent']}% used" if w.get("percent") is not None else "",
                                        w.get("reason") or "", w.get("hint") or "") if x)
        parts.append(f'<p style="margin:8px 0 0;font-size:13px;color:{_COLOR[w["level"]]};"><b>{_esc(title)} — '
                     f'{_esc(w["name"])}</b>{": " + _esc(detail) if detail else ""}</p>')
    return "".join(parts)
