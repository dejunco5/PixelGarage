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


def _fmt_date(iso):
    return datetime.fromisoformat(iso).strftime("%b %-d, %Y") if iso else "—"


_UNIT = {"openai": "tokens", "resend": "emails"}
_MAIN = {"openai": "month", "resend": "monthly"}
_PERIOD = {"month": "this month's budget", "monthly": "this month's limit", "daily": "today's limit"}


def _usage_cells(row):
    """(used text, resets text, note) for one usage row; one fact per cell."""
    if row["provider"] in ("database", "object_storage"):
        return (f"{row['percent']}%" if row.get("percent") is not None else "No data yet"), "—", ""
    note = "Admin key missing or invalid" if row.get("admin_key") in ("missing", "invalid") else ""
    main = next((w for w in row.get("windows") or [] if w["window"] == _MAIN.get(row["provider"])), None)
    if not main:
        return "No data yet", "—", note
    amount = f"{main['used']:,}" + (f" of {main['limit']:,}" if main.get("limit") else "") + f" {_UNIT[row['provider']]}"
    used = f"{main['percent']}% ({amount})" if main.get("percent") is not None else f"{amount} used"
    return used, _fmt_date(main.get("reset_at")), note


def _warning_text(w, rows):
    row = next((r for r in rows if r["provider"] == w["provider"]), {})
    if w["provider"] in ("database", "object_storage"):
        title = f"{w['name']} is {'almost full' if w['level'] == 'critical' else 'filling up'}."
        return title, [f"{w['percent']}% of the space is used.", w.get("hint")]
    if w.get("kind") == "spike":
        m = next((x for x in row.get("windows") or [] if x["window"] == "month"), {})
        return (f"Unusual spike in {w['name']}.",
                [f"{(m.get('today_tokens') or 0):,} tokens today, more than 5 times the 7-day average of about "
                 f"{round(m.get('avg7') or 0):,} a day."])
    if row.get("last_429") and w["level"] == "critical" and w.get("percent") is None:
        return (f"{w['name']} hit its limit.",
                [f"The provider refused a request in the last hour ({row['last_429']['type']}).", w.get("hint")])
    red = w["level"] == "critical"
    return (f"{w['name']} is {'at' if red else 'close to'} its limit.",
            [f"{w['percent']}% of {_PERIOD.get(w.get('window'), 'the limit')} is used." if w.get("percent") is not None else None,
             f"Resets on {_fmt_date(w['reset_at'])}." if w.get("reset_at") else None, w.get("hint") if red else None])


def count_issues(health, usage) -> int:
    return sum(1 for r in health if r["outages"]) + len(usage.get("warnings") or [])


def subject_for(issues: int) -> str:
    return ("Art Garage weekly health: all healthy" if not issues
            else f"Art Garage weekly health: {issues} issue{'s' if issues != 1 else ''}")


_COLOR = {"ok": "#2e7d43", "warning": "#8a6d1f", "critical": "#b23b2e"}
_BOX = {"ok": ("#eaf6ec", "#cfe8d4"), "warning": ("#fdf6e3", "#f0e2b6"), "critical": ("#fdecea", "#f5c6c0")}
_H2 = 'font-family:Fredoka,Arial,sans-serif;font-size:16px;margin:18px 0 8px;'
_TH = 'padding:4px 8px;'
_TD = 'padding:6px 8px;border-bottom:1px solid #eee;'


def _box(level, html, small=False):
    bg, border = _BOX[level]
    size = "font-size:13px;line-height:1.5;" if small else ""
    return (f'<div style="background:{bg};border:1px solid {border};border-radius:10px;padding:12px 16px;'
            f'margin:0 0 12px;color:{_COLOR[level]};{size}">{html}</div>')


def health_section_html(health, usage) -> str:
    rows_u, warnings = usage.get("rows") or [], usage.get("warnings") or []
    parts = ['<p style="margin:0 0 16px;font-size:15px;line-height:1.6;">'
             'Your weekly look at how Art Garage ran over the past 7 days.</p>']
    down = [r for r in health if r["down_since"]]
    for r in down:
        parts.append(_box("critical", f'<b>&#9888; {_esc(r["label"])} is down now.</b><br>'
                                      f'Down since {_esc(r["down_since"].strftime("%b %-d, %H:%M UTC"))}.'))
    if not down and not any(r["outages"] for r in health):
        parts.append(_box("ok", "<b>&#10003; All services were healthy all week.</b>"))
    rows = ""
    for r in health:
        color = _COLOR["ok"] if not r["outages"] else _COLOR["critical"]
        rows += (f'<tr><td style="{_TD}">{_esc(r["label"])}</td>'
                 f'<td style="{_TD}color:{color};font-weight:600;">{_esc(r["text"])}</td></tr>')
    parts.append(f'<h2 style="{_H2}">Service health <span style="color:#8a8a8a;font-size:13px;">(past 7 days)</span></h2>'
                 f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;">'
                 f'<tr style="text-align:left;color:#8a8a8a;"><th style="{_TH}">Service</th><th style="{_TH}">Past 7 days</th></tr>'
                 f'{rows}</table>')
    rows = ""
    for row in rows_u:
        used, resets, note = _usage_cells(row)
        color = _COLOR.get(row.get("level") or "ok", _COLOR["ok"])
        extra = f'<br><span style="color:#8a8a8a;font-size:12px;">{_esc(note)}</span>' if note else ""
        rows += (f'<tr><td style="{_TD}">{_esc(row["name"])}</td><td style="{_TD}color:{color};">{_esc(used)}{extra}</td>'
                 f'<td style="{_TD}color:#8a8a8a;">{_esc(resets)}</td></tr>')
    parts.append(f'<h2 style="{_H2}">Usage limits and space</h2>'
                 f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;margin:0 0 12px;">'
                 f'<tr style="text-align:left;color:#8a8a8a;"><th style="{_TH}">Service</th><th style="{_TH}">Used</th>'
                 f'<th style="{_TH}">Resets</th></tr>{rows}</table>')
    for w in warnings:
        title, lines = _warning_text(w, rows_u)
        body = "".join(f"<br>{_esc(x)}" for x in lines if x)
        parts.append(_box(w["level"], f"<b>{_esc(title)}</b>{body}", small=True))
    return "".join(parts)
