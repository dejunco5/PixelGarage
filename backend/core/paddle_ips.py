"""Paddle source-IP allowlist for webhook hardening.

Paddle publishes the current set of IPs it sends webhooks from at
`{api_base}/ips` (public, no auth), as /32 CIDRs in `data.ipv4_cidrs`. The list
is env-specific (sandbox vs live) and can change, so we fetch + cache it rather
than hardcoding. Signature verification remains the primary control; this is
defense-in-depth.
"""
import time
import ipaddress
import logging

import httpx

from core.config import PADDLE_API_BASE

logger = logging.getLogger(__name__)

_TTL = 6 * 3600  # refresh at most every 6h
_CACHE = {"nets": None, "ts": 0.0}


def _fetch():
    r = httpx.get(f"{PADDLE_API_BASE}/ips", timeout=10)
    r.raise_for_status()
    cidrs = (r.json().get("data") or {}).get("ipv4_cidrs") or []
    return [ipaddress.ip_network(c) for c in cidrs]


def _networks():
    now = time.time()
    if _CACHE["nets"] is None or now - _CACHE["ts"] > _TTL:
        try:
            _CACHE["nets"] = _fetch()
            _CACHE["ts"] = now
        except Exception as e:  # keep any stale cache; never hard-fail here
            logger.warning("Paddle /ips fetch failed: %s", e)
    return _CACHE["nets"]


def is_allowed_ip(ip: str):
    """True/False when the allowlist is known; None when it can't be fetched
    (caller should fail-open since the signature was already verified)."""
    nets = _networks()
    if not nets:
        return None
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in n for n in nets)
