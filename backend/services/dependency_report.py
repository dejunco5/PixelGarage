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
    s = {"total": len(rows), "up_to_date": 0, "outdated": 0, "major_outdated": 0, "unknown": 0}
    for r in rows:
        s[r["status"]] += 1
    return s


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
