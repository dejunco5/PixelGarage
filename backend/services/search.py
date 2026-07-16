import re

from core.db import db


async def suggest_terms(q: str, scope: dict, limit: int = 8):
    """Autocomplete suggestions: distinct makes + 'make model' combos whose text
    contains the typed fragment (substring, case-insensitive), ranked by frequency."""
    q = (q or "").strip()
    if not q:
        return []
    rx = {"$regex": re.escape(q), "$options": "i"}
    pipeline = [
        {"$match": {**scope, "$or": [{"make": rx}, {"model": rx}]}},
        {"$group": {"_id": {"make": "$make", "model": "$model"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 60},
    ]
    rows = await db.car_records.aggregate(pipeline).to_list(60)

    ql = q.lower()
    make_counts = {}
    combos = []
    for r in rows:
        mk = (r["_id"].get("make") or "").strip()
        md = (r["_id"].get("model") or "").strip()
        c = r["count"]
        if mk and mk.lower() not in ("unknown", "none"):
            make_counts[mk] = make_counts.get(mk, 0) + c
        combo = f"{mk} {md}".strip()
        if combo:
            combos.append((combo, c))

    out, seen = [], set()
    for mk, _ in sorted(make_counts.items(), key=lambda x: -x[1]):
        if ql in mk.lower() and mk.lower() not in seen:
            out.append(mk)
            seen.add(mk.lower())
    for combo, _ in sorted(combos, key=lambda x: -x[1]):
        if len(out) >= limit:
            break
        if ql in combo.lower() and combo.lower() not in seen:
            out.append(combo)
            seen.add(combo.lower())
    return out[:limit]
