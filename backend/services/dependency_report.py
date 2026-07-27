"""Admin dependency report: current vs latest versions for Python (backend) and
Node (frontend) packages, with an "update needed" flag.

Latest versions come from PyPI / the npm registry (concurrent, bounded, cached),
so this is admin-only and manually refreshed — not something on a hot path.
"""
import re
import json
import time
import asyncio
import logging
from pathlib import Path

import httpx

logger = logging.getLogger("deps")

_REQS = Path(__file__).resolve().parent.parent / "requirements.txt"
_PKG_JSON = Path("/app/frontend/package.json")
_NODE_MODULES = Path("/app/frontend/node_modules")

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
    async with httpx.AsyncClient(headers={"User-Agent": "PixelGarage-admin"}) as client:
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
    async with httpx.AsyncClient(headers={"User-Agent": "PixelGarage-admin"}) as client:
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
