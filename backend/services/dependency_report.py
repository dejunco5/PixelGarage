"""Admin dependency report: current vs latest versions for Python (backend) and
Node (frontend) packages, with an "update needed" flag.

Latest versions come from PyPI / the npm registry (concurrent, bounded, cached),
so this is admin-only and manually refreshed — not something on a hot path.
"""
from core.leases import run_leased
import os
import re
import json
import time
import asyncio
import logging
from pathlib import Path

import httpx

logger = logging.getLogger("deps")

_REQS = Path(__file__).resolve().parent.parent / "requirements.txt"
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_PKG_JSON = Path(os.environ.get("FRONTEND_PKG_JSON") or (_REPO_ROOT / "frontend" / "package.json"))
_NODE_MODULES = Path(os.environ.get("FRONTEND_NODE_MODULES") or (_REPO_ROOT / "frontend" / "node_modules"))

_CACHE = {"data": None, "ts": 0.0}
_CACHE_TTL = 6 * 3600  # 6h — registries don't move fast; admin can force refresh
_CONCURRENCY = 12
_HTTP_TIMEOUT = 5

_OSV_BATCH = "https://api.osv.dev/v1/querybatch"
_OSV_VULN = "https://api.osv.dev/v1/vulns/"
_SEV_RANK = {"CRITICAL": 0, "HIGH": 1, "MODERATE": 2, "MEDIUM": 2, "LOW": 3, None: 9, "": 9}


def _cmp(installed: str, latest: str) -> str:
    """Return up_to_date / outdated / major_outdated / unknown."""
    if not installed or not latest:
        return "unknown"
    try:
        from packaging.version import Version
        iv, lv = Version(installed), Version(latest)
        if iv >= lv:
            return "up_to_date"
        return "major_outdated" if lv.release[:1] > iv.release[:1] else "outdated"
    except Exception:
        return "up_to_date" if installed == latest else "outdated"


def _clean_range(spec: str) -> str:
    """Strip npm range operators to a bare version for display."""
    return re.sub(r"^[\^~>=<\s]+", "", (spec or "").strip()).split(" ")[0]


def _parse_requirements():
    out = []
    try:
        for line in _REQS.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "==" not in line:
                continue
            name, ver = line.split("==", 1)
            out.append((name.strip(), ver.strip().split(";")[0].strip()))
    except Exception as e:
        logger.error("requirements parse failed: %s", e)
    return out


def _parse_package_json():
    out = []
    try:
        data = json.loads(_PKG_JSON.read_text())
        for section in ("dependencies", "devDependencies"):
            for name, spec in (data.get(section) or {}).items():
                declared = _clean_range(spec)
                installed = declared
                inst_file = _NODE_MODULES / name / "package.json"
                try:
                    installed = json.loads(inst_file.read_text()).get("version", declared)
                except Exception:
                    pass
                out.append((name, installed))
    except Exception as e:
        logger.error("package.json parse failed: %s", e)
    return out


async def _pypi_latest(client, sem, name):
    async with sem:
        try:
            r = await client.get(f"https://pypi.org/pypi/{name}/json", timeout=_HTTP_TIMEOUT)
            r.raise_for_status()
            return (r.json().get("info") or {}).get("version")
        except Exception:
            return None


async def _npm_latest(client, sem, name):
    async with sem:
        try:
            r = await client.get(f"https://registry.npmjs.org/{name}/latest", timeout=_HTTP_TIMEOUT)
            r.raise_for_status()
            return r.json().get("version")
        except Exception:
            return None


async def _resolve(ecosystem, items, fetch):
    sem = asyncio.Semaphore(_CONCURRENCY)
    async with httpx.AsyncClient(headers={"User-Agent": "Art Garage-admin"}) as client:
        latto = await asyncio.gather(*[fetch(client, sem, n) for n, _ in items])
    rows = []
    for (name, installed), latest in zip(items, latto):
        rows.append({
            "name": name,
            "ecosystem": ecosystem,
            "installed": installed,
            "latest": latest,
            "status": _cmp(installed, latest),
        })
    rows.sort(key=lambda r: ({"major_outdated": 0, "outdated": 1, "unknown": 2, "up_to_date": 3}[r["status"]], r["name"].lower()))
    return rows


def _summarize(rows):
    s = {"total": len(rows), "up_to_date": 0, "outdated": 0, "major_outdated": 0, "unknown": 0, "vulnerable": 0}
    for r in rows:
        s[r["status"]] += 1
        if r.get("vulnerable"):
            s["vulnerable"] += 1
    return s


def _osv_ecosystem(eco: str) -> str:
    return "PyPI" if eco == "python" else "npm"


async def _osv_detail(client, sem, vid):
    async with sem:
        try:
            r = await client.get(_OSV_VULN + vid, timeout=_HTTP_TIMEOUT)
            r.raise_for_status()
            d = r.json()
            sev = (d.get("database_specific") or {}).get("severity")
            if not sev:
                arr = d.get("severity") or []
                sev = (arr[0].get("type") if arr else None)
            summary = d.get("summary") or (d.get("details") or "")[:160]
        except Exception:
            sev, summary = None, ""
        return vid, {"id": vid, "severity": (sev or None), "summary": summary,
                     "url": f"https://osv.dev/vulnerability/{vid}"}


async def _enrich_vulns(all_rows):
    """Cross-reference every installed version against OSV.dev advisories."""
    rows = [r for r in all_rows if r.get("installed")]
    if not rows:
        return
    queries = [{"version": r["installed"],
                "package": {"name": r["name"], "ecosystem": _osv_ecosystem(r["ecosystem"])}}
               for r in rows]
    async with httpx.AsyncClient(headers={"User-Agent": "Art Garage-admin"}) as client:
        id_lists = []
        for c in range(0, len(queries), 100):
            chunk = queries[c:c + 100]
            try:
                resp = await client.post(_OSV_BATCH, json={"queries": chunk}, timeout=10)
                resp.raise_for_status()
                results = resp.json().get("results", [])
            except Exception:
                results = []
            while len(results) < len(chunk):
                results.append({})
            for res in results:
                id_lists.append([v.get("id") for v in (res.get("vulns") or []) if v.get("id")])

        unique_ids = {vid for ids in id_lists for vid in ids}
        details = {}
        if unique_ids:
            sem = asyncio.Semaphore(_CONCURRENCY)
            pairs = await asyncio.gather(*[_osv_detail(client, sem, v) for v in unique_ids])
            details = dict(pairs)

    for row, ids in zip(rows, id_lists):
        advisories = [details.get(i, {"id": i, "severity": None, "summary": "",
                                       "url": f"https://osv.dev/vulnerability/{i}"}) for i in ids]
        advisories.sort(key=lambda a: _SEV_RANK.get((a.get("severity") or "").upper(), 9))
        row["vulnerable"] = len(ids) > 0
        row["advisories"] = advisories
        row["max_severity"] = (advisories[0]["severity"] if advisories else None)


def _sort_rows(rows):
    sev = {"CRITICAL": 0, "HIGH": 1, "MODERATE": 2, "MEDIUM": 2, "LOW": 3}
    st = {"major_outdated": 0, "outdated": 1, "unknown": 2, "up_to_date": 3}
    rows.sort(key=lambda r: (
        0 if r.get("vulnerable") else 1,
        sev.get((r.get("max_severity") or "").upper(), 8),
        st[r["status"]],
        r["name"].lower(),
    ))


async def build_report(refresh: bool = False) -> dict:
    now = time.time()
    if not refresh and _CACHE["data"] and (now - _CACHE["ts"]) < _CACHE_TTL:
        return {**_CACHE["data"], "cached": True}

    py_items = _parse_requirements()
    node_items = _parse_package_json()
    python_rows, node_rows = await asyncio.gather(
        _resolve("python", py_items, _pypi_latest),
        _resolve("node", node_items, _npm_latest),
    )
    # Cross-reference installed versions against OSV.dev advisories, then re-sort
    # so vulnerable packages (highest severity first) float to the top.
    await _enrich_vulns(python_rows + node_rows)
    _sort_rows(python_rows)
    _sort_rows(node_rows)
    data = {
        "python": python_rows,
        "node": node_rows,
        "summary": {
            "python": _summarize(python_rows),
            "node": _summarize(node_rows),
        },
        "generated_at": now,
    }
    _CACHE["data"], _CACHE["ts"] = data, now
    return {**data, "cached": False}


# --- background vulnerability monitor ---------------------------------------
_vuln_task = None
_VULN_INTERVAL_SEC = 12 * 3600  # re-scan advisories twice a day


async def check_and_alert_vulns():
    """Rebuild the report and raise an ops alert for any NEWLY appearing advisory
    (a CVE/GHSA that wasn't present last scan). Seen advisory IDs are persisted in
    Mongo so we alert once per genuinely-new advisory, not every scan. The very
    first run just seeds the baseline (no alert for pre-existing advisories)."""
    from core.db import db
    data = await build_report(refresh=True)
    current = {}  # advisory_id -> {package, severity}
    for eco in ("python", "node"):
        for r in data[eco]:
            for a in r.get("advisories", []):
                current[a["id"]] = {"package": r["name"], "ecosystem": eco,
                                    "severity": a.get("severity"), "url": a.get("url")}
    seen_doc = await db.dep_vuln_seen.find_one({"_id": "seen"})
    first_run = seen_doc is None
    seen = set((seen_doc or {}).get("ids", []))
    new_ids = [i for i in current if i not in seen]

    if new_ids and not first_run:
        from services.ops_alerts import alert
        worst = min((current[i]["severity"] or "" for i in new_ids),
                    key=lambda s: {"CRITICAL": 0, "HIGH": 1, "MODERATE": 2, "MEDIUM": 2, "LOW": 3}.get((s or "").upper(), 9),
                    default="")
        sev = (worst or "").upper()
        pkgs = ", ".join(sorted({f"{current[i]['package']} ({current[i]['severity'] or '?'})" for i in new_ids}))
        await alert(
            f"New dependency vulnerability ({len(new_ids)}): {pkgs}",
            {"new_advisories": new_ids, "packages": pkgs},
            throttle_key="dep_vuln_new",
            throttle_sec=3600,
            severity="critical" if sev in ("CRITICAL", "HIGH") else "warning",
        )

    from datetime import datetime, timezone
    await db.dep_vuln_seen.update_one(
        {"_id": "seen"},
        {"$set": {"ids": list(current.keys()), "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
    return {"current": len(current), "new": (0 if first_run else len(new_ids)), "first_run": first_run}


async def _vuln_loop():
    await asyncio.sleep(90)  # let startup settle
    while True:
        try:
            await run_leased("dep_vuln_monitor", _VULN_INTERVAL_SEC, check_and_alert_vulns)
        except Exception as e:
            logger.error("dep vuln monitor error: %s", e)
        await asyncio.sleep(_VULN_INTERVAL_SEC)


def start_dep_vuln_monitor():
    global _vuln_task
    if _vuln_task is None or _vuln_task.done():
        _vuln_task = asyncio.create_task(_vuln_loop())
        logger.info("dependency vulnerability monitor started")


def stop_dep_vuln_monitor():
    global _vuln_task
    if _vuln_task is not None and not _vuln_task.done():
        _vuln_task.cancel()
        _vuln_task = None


# --- weekly admin dependency report email -----------------------------------
# A once-a-week summary of outdated packages + any open OSV advisories, emailed
# to the admin inbox so nobody has to remember to open the dashboard.
_report_task = None
_REPORT_CHECK_INTERVAL_SEC = 3600     # wake hourly; the weekday/hour gate + a
_REPORT_WEEKDAY = 0                    # Monday (0=Mon .. 6=Sun)
_REPORT_HOUR_UTC = 9                   # 09:00 UTC
_REPORT_MAX_ROWS = 40                  # cap each ecosystem list in the email


def _outdated_rows(rows):
    return [r for r in rows if r.get("status") in ("outdated", "major_outdated")]


def _vuln_rows(rows):
    return [r for r in rows if r.get("vulnerable")]


def _dep_report_body(data: dict) -> str:
    from services.email import _esc
    from core.config import APP_URL

    py, node = data.get("python", []), data.get("node", [])
    ps, ns = data["summary"]["python"], data["summary"]["node"]
    vuln = _vuln_rows(py) + _vuln_rows(node)

    def _num(sec, key):
        return sec.get(key, 0)

    parts = []
    parts.append(
        f'<p style="margin:0 0 16px;font-size:15px;line-height:1.6;">'
        f'Weekly snapshot of Art Garage dependencies. '
        f'<b>Backend:</b> {_num(ps,"outdated")} outdated, {_num(ps,"major_outdated")} major behind. '
        f'<b>Frontend:</b> {_num(ns,"outdated")} outdated, {_num(ns,"major_outdated")} major behind.'
        f'</p>'
    )

    # Vulnerabilities first (highlighted).
    if vuln:
        rows_html = ""
        for r in vuln:
            adv = r.get("advisories", [])
            sev = (r.get("max_severity") or "?")
            links = ", ".join(
                f'<a href="{_esc(a.get("url"))}" style="color:#b23b2e;">{_esc(a.get("id"))}</a>'
                for a in adv[:4]
            )
            rows_html += (
                f'<tr><td style="padding:6px 8px;border-bottom:1px solid #f0d9d5;">'
                f'<b>{_esc(r["name"])}</b> <span style="color:#8a8a8a;">({_esc(r["ecosystem"])})</span></td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid #f0d9d5;">{_esc(sev)}</td>'
                f'<td style="padding:6px 8px;border-bottom:1px solid #f0d9d5;">{links}</td></tr>'
            )
        parts.append(
            f'<div style="background:#fdecea;border:1px solid #f5c6c0;border-radius:10px;padding:14px 16px;margin:0 0 18px;">'
            f'<div style="font-weight:700;color:#b23b2e;margin-bottom:8px;">'
            f'&#9888; {len(vuln)} package(s) with open advisories</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;">'
            f'<tr style="text-align:left;color:#8a8a8a;"><th style="padding:4px 8px;">Package</th>'
            f'<th style="padding:4px 8px;">Severity</th><th style="padding:4px 8px;">Advisories</th></tr>'
            f'{rows_html}</table></div>'
        )
    else:
        parts.append(
            '<div style="background:#eaf6ec;border:1px solid #cfe8d4;border-radius:10px;'
            'padding:12px 16px;margin:0 0 18px;color:#2e7d43;font-weight:600;">'
            '&#10003; No known vulnerabilities in any installed package.</div>'
        )

    # Outdated tables per ecosystem.
    def _table(title, rows):
        od = _outdated_rows(rows)
        if not od:
            return (f'<h2 style="font-family:Fredoka,Arial,sans-serif;font-size:16px;margin:18px 0 8px;">{title}</h2>'
                    '<p style="margin:0 0 8px;color:#2e7d43;">All up to date.</p>')
        shown = od[:_REPORT_MAX_ROWS]
        body = ""
        for r in shown:
            tag = "major" if r["status"] == "major_outdated" else "minor"
            color = "#b23b2e" if tag == "major" else "#8a6d1f"
            body += (
                f'<tr><td style="padding:5px 8px;border-bottom:1px solid #eee;">{_esc(r["name"])}</td>'
                f'<td style="padding:5px 8px;border-bottom:1px solid #eee;color:#8a8a8a;">{_esc(r.get("installed"))}</td>'
                f'<td style="padding:5px 8px;border-bottom:1px solid #eee;">&rarr; {_esc(r.get("latest"))}</td>'
                f'<td style="padding:5px 8px;border-bottom:1px solid #eee;color:{color};font-weight:600;">{tag}</td></tr>'
            )
        more = (f'<p style="margin:6px 0 0;color:#8a8a8a;font-size:12px;">'
                f'+ {len(od) - len(shown)} more (see dashboard)</p>') if len(od) > len(shown) else ""
        return (
            f'<h2 style="font-family:Fredoka,Arial,sans-serif;font-size:16px;margin:18px 0 8px;">{title} '
            f'<span style="color:#8a8a8a;font-size:13px;">({len(od)} outdated)</span></h2>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;">'
            f'<tr style="text-align:left;color:#8a8a8a;"><th style="padding:4px 8px;">Package</th>'
            f'<th style="padding:4px 8px;">Installed</th><th style="padding:4px 8px;">Latest</th>'
            f'<th style="padding:4px 8px;">Update</th></tr>{body}</table>{more}'
        )

    parts.append(_table("Backend (Python)", py))
    parts.append(_table("Frontend (Node)", node))
    parts.append(
        f'<div style="margin-top:22px;">'
        f'<a href="{APP_URL}/admin" style="display:inline-block;background:#ff7a45;color:#fff;'
        f'text-decoration:none;font-family:Fredoka,Arial,sans-serif;font-weight:700;'
        f'padding:12px 24px;border-radius:10px;">Open dependency dashboard</a></div>'
    )
    return "".join(parts)


def _weekly_email_html(health_html: str, data: dict) -> str:
    """Combined Monday email: service health first, then the add-ons (dependency) report."""
    from services.email import _shell
    body = (health_html
            + '<hr style="border:none;border-top:1px solid #eee;margin:24px 0;">'
            + '<h2 style="font-family:Fredoka,Arial,sans-serif;font-size:18px;margin:0 0 10px;">Add-ons</h2>'
            + _dep_report_body(data))
    footer = ("This is an automated weekly health update for Art Garage admins. "
              "It is sent to the admin inbox regardless of user email preferences.")
    return _shell("Weekly health update", body, footer_html=footer)


async def send_weekly_dep_report(force: bool = False) -> dict:
    """Build the report and email a summary to the admin inbox. Weekly-guarded via
    an atomic per-ISO-week claim in `dep_report_state` so restarts/replicas send
    at most once per week. `force=True` bypasses the guard (admin test button)."""
    from datetime import datetime, timezone
    from pymongo.errors import DuplicateKeyError
    from core.db import db
    from core.config import ADMIN_INBOX
    from services.email import enqueue_email

    from core.config import IS_LOCAL_DEV
    from services import health_report as hr

    week = datetime.now(timezone.utc).strftime("%G-W%V")

    if not ADMIN_INBOX:
        return {"sent": False, "reason": "no_admin_inbox"}
    if IS_LOCAL_DEV and not force:  # preview shares the email account: automatic send is production-only
        return {"sent": False, "reason": "preview_no_auto_send"}

    # Build the report FIRST (network calls to PyPI/npm/OSV). Only claim the week
    # after a successful build, so a transient network failure never burns that
    # week's digest — the next eligible tick simply retries.
    data = await build_report(refresh=True)
    health, usage = await hr.service_health(), await hr.usage_snapshot()
    issues = hr.count_issues(health, usage)
    ps, ns = data["summary"]["python"], data["summary"]["node"]
    vuln_n = ps.get("vulnerable", 0) + ns.get("vulnerable", 0)

    # Atomic per-ISO-week claim: placed right before send so exactly one
    # worker/replica proceeds to enqueue (no duplicate emails).
    if not force:
        try:
            res = await db.dep_report_state.update_one(
                {"_id": "weekly", "last_week": {"$ne": week}},
                {"$set": {"last_week": week, "updated_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True,
            )
            claimed = res.modified_count > 0 or res.upserted_id is not None
        except DuplicateKeyError:
            claimed = False  # another worker/replica already claimed this week
        if not claimed:
            return {"sent": False, "reason": "already_sent_this_week", "week": week}

    subj = hr.subject_for(issues)
    if vuln_n:
        subj += f" \u00b7 {vuln_n} vulnerable add-on(s)"
    html = _weekly_email_html(hr.health_section_html(health, usage), data)
    await enqueue_email(ADMIN_INBOX, subj, html)
    logger.info("weekly health update enqueued to %s (week=%s, issues=%d, vulnerable=%d)", ADMIN_INBOX, week, issues, vuln_n)
    return {"sent": True, "email": ADMIN_INBOX, "week": week, "vulnerable": vuln_n, "issues": issues, "subject": subj}


async def _report_loop():
    from datetime import datetime, timezone
    await asyncio.sleep(120)  # let startup settle
    while True:
        try:
            now = datetime.now(timezone.utc)
            if now.weekday() == _REPORT_WEEKDAY and now.hour == _REPORT_HOUR_UTC:
                await run_leased("dep_weekly_report", 3 * 3600, send_weekly_dep_report)  # no-op in preview (production-only auto send)
        except Exception as e:
            logger.error("weekly dep report error: %s", e)
        await asyncio.sleep(_REPORT_CHECK_INTERVAL_SEC)


def start_weekly_dep_report():
    global _report_task
    if _report_task is None or _report_task.done():
        _report_task = asyncio.create_task(_report_loop())
        logger.info("weekly dependency report scheduler started")


def stop_weekly_dep_report():
    global _report_task
    if _report_task is not None and not _report_task.done():
        _report_task.cancel()
        _report_task = None
