
from core.db import db
from core.filters import prefix_match, with_cond


async def suggest_terms(q: str, scope: dict, limit: int = 8):
    """Autocomplete suggestions: distinct makes + 'make model' combos that have a word starting with each typed
    word (index-backed, case-insensitive), ranked by frequency."""
    q = (q or "").strip()
    if not q:
        return []
    pipeline = [
        {"$match": with_cond(scope, prefix_match("sw", q, ("make", "model")))},
        {"$group": {"_id": {"make": "$make", "model": "$model"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}},
        {"$limit": 60},
    ]
    return _from_rows(await db.car_records.aggregate(pipeline).to_list(60), q, limit)


async def _vocab_rows(match: dict):
    rows = await db.car_records.aggregate([
        {"$match": match},
        {"$group": {"_id": {"make": "$make", "model": "$model"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}},
    ], allowDiskUse=True).to_list(None)
    return [[r["_id"].get("make"), r["_id"].get("model"), r["count"]] for r in rows]


async def vocab(scope: dict):
    """Every (make, model) with its count for a scope, most common first (precomputed for the community feed)."""
    from datetime import datetime, timezone
    at = datetime.now(timezone.utc).isoformat()
    return {"at": at, "rows": await _vocab_rows({**scope, "created_at": {"$lte": at}})}


async def fresh_vocab(stored: dict, scope: dict):
    """The precomputed vocabulary plus vehicles added since it was built (indexed created_at), so new makes show
    up straight away."""
    extra = await _vocab_rows({**scope, "created_at": {"$gt": stored["at"]}})
    if not extra:
        return stored["rows"]
    counts = {(mk, md): c for mk, md, c in stored["rows"]}
    for mk, md, c in extra:
        counts[(mk, md)] = counts.get((mk, md), 0) + c
    return [[mk, md, c] for (mk, md), c in sorted(counts.items(), key=lambda x: (-x[1], x[0][0] or "", x[0][1] or ""))]


def suggest_from_vocab(rows, q: str, limit: int = 8):
    """Same answer as suggest_terms over the precomputed vocabulary (same word-prefix match, same top 60)."""
    q = (q or "").strip()
    words = q.lower().split()[:6]
    if not words:
        return []
    hit = []
    for mk, md, c in rows:
        have = (f"{mk or ''} {md or ''}").lower().split()
        if all(any(h.startswith(w) for h in have) for w in words):
            hit.append({"_id": {"make": mk, "model": md}, "count": c})
            if len(hit) == 60:
                break
    return _from_rows(hit, q, limit)


def _from_rows(rows, q, limit):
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
