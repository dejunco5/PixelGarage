import re

from fastapi import APIRouter, HTTPException, Depends

from core.cache import cached
from core.db import db
from core.deps import optional_user
from core.feeds import known_filter
import random
from core.filters import split_multi

router = APIRouter()

_LIST_PROJECTION = {
    "_id": 0, "key": 1, "make": 1, "model": 1, "trim": 1, "trim_key": 1, "generation": 1,
    "year_range": 1, "vehicle_type": 1, "fun_facts": 1, "type_key": 1,
}

_SORTS = {"name": ("make", 1), "newest": ("created_at", -1)}


def _search_filter(q: str) -> dict:
    q = (q or "").strip()
    if not q:
        return {}
    rx = {"$regex": re.escape(q), "$options": "i"}
    return {"$or": [{"make": rx}, {"model": rx}, {"generation": rx}]}


def _display_trim(doc: dict) -> str:
    """Prefer the properly-cased `trim` persisted alongside newer entries
    (routes/vehicle.py); entries written before that field existed only have
    the lowercased `trim_key` matching key, so approximate a display form —
    short values are usually acronyms (GT, SE, SV), longer ones read fine
    title-cased. Self-corrects over time as real scans repopulate `trim`."""
    trim = (doc.get("trim") or "").strip()
    if trim:
        return trim
    key = (doc.get("trim_key") or "").strip()
    if not key:
        return ""
    return key.upper() if len(key) <= 3 else key.title()


# Groups entries into one row per model (make + model, toys kept apart from the real vehicle).
_MODEL_FIELDS = {"$addFields": {
    "_mm": {"$ifNull": ["$make_model_key", {"$toLower": {"$concat": [
        {"$ifNull": ["$make", ""]}, "|", {"$ifNull": ["$model", ""]}]}}]},
    "_toy": {"$or": [{"$eq": ["$type_key", "diecast"]},
                     {"$eq": [{"$toLower": {"$ifNull": ["$vehicle_type", ""]}}, "diecast"]}]},
}}
_BY_MODEL = {"$group": {
    "_id": {"mm": "$_mm", "toy": "$_toy"},
    "versions": {"$sum": 1}, "newest": {"$max": "$created_at"},
    **{f: {"$first": f"${f}"} for f in
       ("make", "model", "vehicle_type", "key", "trim", "trim_key", "generation", "year_range", "fun_facts", "type_key")},
}}


def _is_toy_entry(d: dict) -> bool:
    return d.get("type_key") == "diecast" or str(d.get("vehicle_type") or "").lower() == "diecast"


def _community_query(user, pairs):
    """Vehicles already visible in the Community feed for these (make, model, toy) pairs."""
    ors = [{"make": mk, "model": md, "vehicle_type": "Diecast" if toy else {"$nin": ["Diecast", "None", None]}}
           for mk, md, toy in pairs if mk and md]
    q = known_filter(user)
    q.pop("vehicle_type", None)
    q["$or"] = ors
    return q


async def _representative_images(pairs: list, user) -> dict:
    """Newest community artwork per model, else the newest photo — one round trip each."""
    pairs = [(mk, md, toy) for mk, md, toy in pairs if mk and md]
    if not pairs:
        return {}
    out = {}
    for field, extra in (("sprite_image", {"sprite_image": {"$nin": [None, ""]}}),
                         ("original_image", {"original_image": {"$nin": [None, ""]}})):
        rows = await db.car_records.aggregate([
            {"$match": {**_community_query(user, pairs), **extra}},
            {"$sort": {"created_at": -1}},
            {"$group": {"_id": {"mk": "$make", "md": "$model", "toy": {"$eq": ["$vehicle_type", "Diecast"]}},
                        "img": {"$first": f"${field}"}}},
        ]).to_list(len(pairs) * 2)
        for r in rows:
            out.setdefault((r["_id"]["mk"], r["_id"]["md"], r["_id"]["toy"]), r["img"])
    return out


def _year(v):
    m = re.search(r"\d{4}", str(v or ""))
    return int(m.group()) if m else None


def _matches_version(rec: dict, v: dict) -> bool:
    """Same trim and generation, or same trim within the version's years when it has no generation."""
    if (rec.get("trim") or "").strip().lower() != (v.get("trim_key") or "").lower():
        return False
    gen = (v.get("gen_key") or "").lower()
    if gen:
        return (rec.get("generation") or "").strip().lower() == gen
    ry = _year(rec.get("year"))
    return bool(ry) and (v.get("year_start") or 0) <= ry <= (v.get("year_end") or 9999)


async def _model_records(user, make, model, toy, limit=300):
    return await db.car_records.find(
        _community_query(user, [(make, model, toy)]),
        {"_id": 0, "trim": 1, "generation": 1, "year": 1, "sprite_image": 1, "original_image": 1},
    ).sort("created_at", -1).to_list(limit)


@router.get("/encyclopedia")
async def list_encyclopedia(
    q: str = "", type: str = "all", make: str = "all", sort: str = "name",
    skip: int = 0, limit: int = 30, user: dict = Depends(optional_user),
):
    limit = max(1, min(limit, 50))
    skip = max(0, skip)

    match = _search_filter(q)
    types = split_multi(type)
    if types:
        match["vehicle_type"] = types[0] if len(types) == 1 else {"$in": types}
    makes = split_multi(make)
    if makes:
        match["make"] = makes[0] if len(makes) == 1 else {"$in": makes}

    order = {"newest": -1, "_id.mm": 1} if sort == "newest" else {"make": 1, "model": 1, "_id.mm": 1}
    docs = await db.vehicle_info.aggregate([
        {"$match": match}, _MODEL_FIELDS, {"$sort": {"created_at": -1}}, _BY_MODEL,
        {"$sort": order}, {"$skip": skip}, {"$limit": limit},
    ], collation={"locale": "en", "strength": 2}).to_list(limit)

    images = await _representative_images(
        [(d.get("make"), d.get("model"), _is_toy_entry(d)) for d in docs], user
    )
    for d in docs:
        gid = d.pop("_id")
        d["model_key"], d["toy"] = gid["mm"], bool(gid["toy"])
        d.pop("newest", None)
        d["trim"] = _display_trim(d)
        d.pop("trim_key", None)
        d["fun_fact"] = (d.pop("fun_facts", None) or [None])[0]
        d["image"] = images.get((d.get("make"), d.get("model"), _is_toy_entry(d)))
        d.pop("type_key", None)
    return docs


async def _version_images(versions: list, toy: bool, user) -> dict:
    """Per version: newest community artwork of that exact version, else its newest photo."""
    if not versions:
        return {}
    recs = await _model_records(user, versions[0]["make"], versions[0]["model"], toy)
    out = {}
    for v in versions:
        matching = [r for r in recs if _matches_version(r, v)]
        art = next((r["sprite_image"] for r in matching if r.get("sprite_image")), None)
        out[v["key"]] = art or next((r["original_image"] for r in matching if r.get("original_image")), None)
    return out


@router.get("/encyclopedia/models/{model_key}")
async def get_encyclopedia_model(model_key: str, toy: bool = False, user: dict = Depends(optional_user)):
    """Every version (generation / trim / years) of one model, newest production first."""
    docs = await db.vehicle_info.aggregate([
        _MODEL_FIELDS, {"$match": {"_mm": model_key.lower(), "_toy": toy}},
        {"$sort": {"year_start": -1, "generation": 1, "trim": 1}},
        {"$project": {**_LIST_PROJECTION, "year_start": 1, "year_end": 1, "gen_key": 1}},
    ]).to_list(200)
    if not docs:
        raise HTTPException(status_code=404, detail="Model not found")
    thumbs = await _version_images(docs, toy, user)
    for d in docs:
        d["image"] = thumbs.get(d["key"])
        for f in ("year_start", "year_end", "gen_key"):
            d.pop(f, None)
        d["trim"] = _display_trim(d)
        d.pop("trim_key", None)
        d["fun_fact"] = (d.pop("fun_facts", None) or [None])[0]
        d.pop("type_key", None)
    first = docs[0]
    return {
        "make": first["make"], "model": first["model"], "vehicle_type": first.get("vehicle_type"),
        "toy": toy, "versions": docs,
    }


@router.get("/encyclopedia/models/{model_key}/media")
async def get_encyclopedia_media(model_key: str, toy: bool = False, version: str = "",
                                 user: dict = Depends(optional_user)):
    """Shuffled community vehicles (artwork + photo pairs) for a model, or one version of it."""
    ref = await db.vehicle_info.find_one(
        {"key": version} if version else {"make_model_key": model_key.lower()},
        {"_id": 0, "make": 1, "model": 1, "trim_key": 1, "gen_key": 1, "year_start": 1, "year_end": 1},
    )
    if not ref:
        raise HTTPException(status_code=404, detail="Not found")
    recs = await _model_records(user, ref["make"], ref["model"], toy, limit=120)
    if version:
        recs = [r for r in recs if _matches_version(r, ref)]
    # One item per vehicle, its artwork paired with its photo (either may be missing).
    items = [{"sprite": r.get("sprite_image") or None, "photo": r.get("original_image") or None}
             for r in recs if r.get("sprite_image") or r.get("original_image")]
    random.shuffle(items)
    return {"items": items[:40]}


@router.get("/encyclopedia/suggest")
async def suggest_encyclopedia(q: str = "", user: dict = Depends(optional_user)):
    q = (q or "").strip()
    if not q:
        return []
    rx = {"$regex": re.escape(q), "$options": "i"}
    rows = await db.vehicle_info.find(
        {"$or": [{"make": rx}, {"model": rx}]}, {"_id": 0, "make": 1, "model": 1}
    ).limit(60).to_list(60)
    ql = q.lower()
    out, seen = [], set()
    for r in rows:
        mk, md = (r.get("make") or "").strip(), (r.get("model") or "").strip()
        for candidate in (mk, f"{mk} {md}".strip()):
            if candidate and ql in candidate.lower() and candidate.lower() not in seen:
                out.append(candidate)
                seen.add(candidate.lower())
    return out[:8]


@router.get("/encyclopedia/type-counts")
async def encyclopedia_type_counts(q: str = "", make: str = "", user: dict = Depends(optional_user)):
    async def _compute():
        match = _search_filter(q)
        makes = split_multi(make)
        if makes:
            match["make"] = makes[0] if len(makes) == 1 else {"$in": makes}
        pipeline = [
            {"$match": match}, _MODEL_FIELDS, _BY_MODEL,
            {"$group": {"_id": {"$ifNull": ["$vehicle_type", "Car"]}, "count": {"$sum": 1}}},
        ]
        rows = await db.vehicle_info.aggregate(pipeline).to_list(100)
        counts, total = {}, 0
        for r in rows:
            key = r["_id"] or "Car"
            counts[key] = counts.get(key, 0) + r["count"]
            total += r["count"]
        return {"total": total, "counts": counts}

    mk = ",".join(split_multi(make))
    return await cached(f"encyclopedia:type-counts:{(q or '').strip().lower()}:{mk.lower()}", 60, _compute)


@router.get("/encyclopedia/make-counts")
async def encyclopedia_make_counts(q: str = "", type: str = "", user: dict = Depends(optional_user)):
    async def _compute():
        match = _search_filter(q)
        types = split_multi(type)
        if types:
            match["vehicle_type"] = types[0] if len(types) == 1 else {"$in": types}
        pipeline = [
            {"$match": match}, _MODEL_FIELDS, _BY_MODEL,
            {"$group": {"_id": "$make", "count": {"$sum": 1}}},
        ]
        rows = await db.vehicle_info.aggregate(pipeline).to_list(500)
        counts, total = {}, 0
        for r in rows:
            key = r["_id"] or "Unknown"
            counts[key] = counts.get(key, 0) + r["count"]
            total += r["count"]
        return {"total": total, "counts": counts}

    tp = ",".join(split_multi(type))
    return await cached(f"encyclopedia:make-counts:{(q or '').strip().lower()}:{tp.lower()}", 60, _compute)


@router.get("/encyclopedia/{key}")
async def get_encyclopedia_entry(key: str, user: dict = Depends(optional_user)):
    doc = await db.vehicle_info.find_one({"key": key}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Entry not found")
    doc["trim"] = _display_trim(doc)
    doc.pop("trim_key", None)
    doc["toy"] = _is_toy_entry(doc)
    return doc
