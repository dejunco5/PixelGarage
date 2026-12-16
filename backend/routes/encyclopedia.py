import re

from fastapi import APIRouter, HTTPException, Depends

from core.cache import cached
from core.db import db
from core.deps import optional_user
from core.feeds import known_filter
import random
from core.filters import split_multi
from services.vehicle_types import kind_of

router = APIRouter()

_CASELESS = {"locale": "en", "strength": 2}  # make/model match regardless of capitalisation

_LIST_PROJECTION = {
    "_id": 0, "key": 1, "make": 1, "model": 1, "trim": 1, "trim_key": 1, "generation": 1,
    "year_range": 1, "vehicle_type": 1, "fun_facts": 1, "type_key": 1,
}

_SORTS = {"name": ("make", 1), "newest": ("created_at", -1)}


def _search_filter(q: str) -> dict:
    """Every word must appear in the make, model, generation or trim ("Dodge Viper" works)."""
    words = (q or "").split()
    if not words:
        return {}
    ors = [{"$or": [{f: {"$regex": re.escape(w), "$options": "i"}} for f in ("make", "model", "generation", "trim")]}
           for w in words[:6]]
    return ors[0] if len(ors) == 1 else {"$and": ors}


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


# Groups entries into one row per model (make + model); toy and fictional versions sit inside it.
_MODEL_FIELDS = {"$addFields": {
    "_mm": {"$ifNull": ["$make_model_key", {"$toLower": {"$concat": [
        {"$ifNull": ["$make", ""]}, "|", {"$ifNull": ["$model", ""]}]}}]},
}}
_BY_MODEL = {"$group": {
    "_id": "$_mm",
    "versions": {"$sum": 1}, "newest": {"$max": "$created_at"},
    **{f: {"$first": f"${f}"} for f in
       ("make", "model", "vehicle_type", "key", "trim", "trim_key", "generation", "year_range", "fun_facts", "type_key")},
}}


def _variant(d: dict) -> str:
    """'toy' | 'fictional' | '' for an encyclopedia version (type_key "diecast" = toy)."""
    return {"diecast": "toy", "fictional": "fictional"}.get(d.get("type_key") or "", "")


def _community_query(user, pairs):
    """Vehicles already visible in the Community feed for these (make, model) pairs."""
    q = known_filter(user)
    q["$or"] = [{"make": mk, "model": md} for mk, md in pairs if mk and md]
    return q


async def _representative_images(pairs: list, user) -> dict:
    """Newest community artwork per model, else the newest photo — one round trip each."""
    pairs = [(mk, md) for mk, md in pairs if mk and md]
    if not pairs:
        return {}
    out = {}
    for field, extra in (("sprite_image", {"sprite_image": {"$nin": [None, ""]}}),
                         ("original_image", {"original_image": {"$nin": [None, ""]}})):
        rows = await db.car_records.aggregate([
            {"$match": {**_community_query(user, pairs), **extra}},
            {"$sort": {"created_at": -1}},
            {"$group": {"_id": {"mk": {"$toLower": "$make"}, "md": {"$toLower": "$model"}},
                        "img": {"$first": f"${field}"}}},
        ], collation=_CASELESS).to_list(len(pairs) * 2)
        for r in rows:
            out.setdefault((r["_id"]["mk"], r["_id"]["md"]), r["img"])
    return out


def _year(v):
    m = re.search(r"\d{4}", str(v or ""))
    return int(m.group()) if m else None


def _matches_version(rec: dict, v: dict) -> bool:
    """Same toy/fictional kind and trim, plus same generation (or years when it has no generation)."""
    if kind_of(rec) != _variant(v):
        return False
    if (rec.get("trim") or "").strip().lower() != (v.get("trim_key") or "").lower():
        return False
    gen = (v.get("gen_key") or "").lower()
    if gen:
        return (rec.get("generation") or "").strip().lower() == gen
    ry = _year(rec.get("year"))
    return bool(ry) and (v.get("year_start") or 0) <= ry <= (v.get("year_end") or 9999)


async def _spotted_by(user, make, model) -> int:
    """How many members have a community-visible vehicle of this make + model."""
    rows = await db.car_records.aggregate([
        {"$match": _community_query(user, [(make, model)])},
        {"$group": {"_id": "$user_id"}}, {"$count": "n"},
    ], collation=_CASELESS).to_list(1)
    return rows[0]["n"] if rows else 0


async def _model_records(user, make, model, limit=300):
    return await db.car_records.find(
        _community_query(user, [(make, model)]),
        {"_id": 0, "trim": 1, "generation": 1, "year": 1, "sprite_image": 1, "original_image": 1,
         "is_toy": 1, "is_fictional": 1},
    ).collation(_CASELESS).sort("created_at", -1).to_list(limit)


@router.get("/encyclopedia")
async def list_encyclopedia(
    q: str = "", type: str = "all", make: str = "all", sort: str = "name", body: str = "",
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
    bodies = split_multi(body)
    if bodies:
        match["body_style"] = {"$in": bodies}  # entries with no body style drop out

    order = {"newest": -1, "_id": 1} if sort == "newest" else {"make": 1, "model": 1, "_id": 1}
    docs = await db.vehicle_info.aggregate([
        {"$match": match}, _MODEL_FIELDS, {"$sort": {"created_at": -1}}, _BY_MODEL,
        {"$sort": order}, {"$skip": skip}, {"$limit": limit},
    ], collation={"locale": "en", "strength": 2}).to_list(limit)

    images = await _representative_images(
        [(d.get("make"), d.get("model")) for d in docs], user
    )
    for d in docs:
        d["model_key"] = d.pop("_id")
        d.pop("newest", None)
        d["trim"] = _display_trim(d)
        d.pop("trim_key", None)
        d["fun_fact"] = (d.pop("fun_facts", None) or [None])[0]
        d["image"] = images.get(((d.get("make") or "").lower(), (d.get("model") or "").lower()))
        d["variant"] = _variant(d)
        d.pop("type_key", None)
    return docs


async def _version_images(versions: list, user) -> dict:
    """Per version: newest community artwork of that exact version, else its newest photo."""
    if not versions:
        return {}
    recs = await _model_records(user, versions[0]["make"], versions[0]["model"])
    out = {}
    for v in versions:
        matching = [r for r in recs if _matches_version(r, v)]
        art = next((r["sprite_image"] for r in matching if r.get("sprite_image")), None)
        out[v["key"]] = art or next((r["original_image"] for r in matching if r.get("original_image")), None)
    return out


@router.get("/encyclopedia/models/{model_key}")
async def get_encyclopedia_model(model_key: str, user: dict = Depends(optional_user)):
    """Every version (generation / trim / years, plus toy and fictional versions) of one model."""
    docs = await db.vehicle_info.aggregate([
        _MODEL_FIELDS, {"$match": {"_mm": model_key.lower()}},
        {"$sort": {"year_start": -1, "generation": 1, "trim": 1}},
        {"$project": {**_LIST_PROJECTION, "year_start": 1, "year_end": 1, "gen_key": 1}},
    ]).to_list(200)
    if not docs:
        raise HTTPException(status_code=404, detail="Model not found")
    thumbs = await _version_images(docs, user)
    for d in docs:
        d["image"] = thumbs.get(d["key"])
        d["variant"] = _variant(d)
        for f in ("year_start", "year_end", "gen_key"):
            d.pop(f, None)
        d["trim"] = _display_trim(d)
        d.pop("trim_key", None)
        d["fun_fact"] = (d.pop("fun_facts", None) or [None])[0]
        d.pop("type_key", None)
    first = next((d for d in docs if not d["variant"]), docs[0])
    return {
        "make": first["make"], "model": first["model"], "vehicle_type": first.get("vehicle_type"),
        "versions": docs,
        "spotted_by": await _spotted_by(user, first["make"], first["model"]),
    }


@router.get("/encyclopedia/models/{model_key}/media")
async def get_encyclopedia_media(model_key: str, version: str = "",
                                 user: dict = Depends(optional_user)):
    """Shuffled community vehicles (artwork + photo pairs) for a model, or one version of it."""
    proj = {"_id": 0, "make": 1, "model": 1, "trim_key": 1, "gen_key": 1, "year_start": 1, "year_end": 1, "type_key": 1}
    if version:
        ref = await db.vehicle_info.find_one({"key": version}, proj)
    else:
        rows = await db.vehicle_info.aggregate([_MODEL_FIELDS, {"$match": {"_mm": model_key.lower()}},
                                                {"$limit": 1}, {"$project": proj}]).to_list(1)
        ref = rows[0] if rows else None
    if not ref:
        raise HTTPException(status_code=404, detail="Not found")
    recs = await _model_records(user, ref["make"], ref["model"], limit=120)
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
    rows = await db.vehicle_info.find(
        _search_filter(q), {"_id": 0, "make": 1, "model": 1}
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


@router.get("/encyclopedia/body-counts")
async def encyclopedia_body_counts(q: str = "", type: str = "", make: str = "", user: dict = Depends(optional_user)):
    """Models per body style (respects search, type and make); entries without one are left out."""
    async def _compute():
        match = {**_search_filter(q), "body_style": {"$nin": [None, ""]}}
        types, makes = split_multi(type), split_multi(make)
        if types:
            match["vehicle_type"] = {"$in": types}
        if makes:
            match["make"] = {"$in": makes}
        rows = await db.vehicle_info.aggregate([
            {"$match": match}, _MODEL_FIELDS,
            {"$group": {"_id": {"mm": "$_mm", "b": "$body_style"}}},
            {"$group": {"_id": "$_id.b", "count": {"$sum": 1}}},
        ], collation=_CASELESS).to_list(50)
        return {"counts": {r["_id"]: r["count"] for r in rows if r["_id"]}}

    key = f"{(q or '').strip().lower()}:{','.join(split_multi(type)).lower()}:{','.join(split_multi(make)).lower()}"
    return await cached(f"encyclopedia:body-counts:{key}", 60, _compute)


def _year_bounds(year_range: str):
    """'1974–1989' / '2019-present' / '2005' -> (lo, hi) ints, or None when there is no range."""
    years = [int(y) for y in re.findall(r"(?:19|20)\d{2}", year_range or "")]
    if not years:
        return None
    open_ended = re.search(r"present|now|current", year_range, re.I)
    return min(years), 9999 if open_ended else max(years)


@router.get("/encyclopedia/similar")
async def encyclopedia_similar(key: str, limit: int = 6, user: dict = Depends(optional_user)):
    """Up to `limit` other models like this entry: same body style (+4), vehicle type (+2), overlapping years (+2),
    same make (+1); needs a shared style/type/make and a score of 2+. Entries without a body style rank on the
    rest. One row per make/model."""
    me = await db.vehicle_info.find_one({"key": key}, {"_id": 0})
    if not me:
        raise HTTPException(status_code=404, detail="Entry not found")
    body, vtype, make = me.get("body_style") or "", me.get("vehicle_type") or "", (me.get("make") or "").lower()
    ors = [{"vehicle_type": vtype}, {"make": {"$regex": f"^{re.escape(me.get('make') or '')}$", "$options": "i"}}]
    if body:
        ors.append({"body_style": body})
    proj = {"_id": 0, "key": 1, "make": 1, "model": 1, "make_model_key": 1, "body_style": 1, "vehicle_type": 1,
            "year_start": 1, "year_end": 1, "year_range": 1, "generation": 1, "trim": 1}
    cands = await db.vehicle_info.find({"$or": ors, "make_model_key": {"$ne": me.get("make_model_key")}}, proj).limit(3000).to_list(3000)
    ys, ye = me.get("year_start"), me.get("year_end")

    def score(c):
        s = 4 if body and c.get("body_style") == body else 0
        s += 2 if vtype and c.get("vehicle_type") == vtype else 0
        if ys and c.get("year_start") and (c.get("year_end") or 9999) >= ys and c["year_start"] <= (ye or 9999):
            s += 2
        s += 1 if make and (c.get("make") or "").lower() == make else 0
        return s

    best = {}
    for c in cands:
        c["score"] = score(c)
        related = (body and c.get("body_style") == body) or c.get("vehicle_type") == vtype or (c.get("make") or "").lower() == make
        if related and c["score"] >= 2 and c["score"] > best.get(c["make_model_key"], {}).get("score", -1):
            best[c["make_model_key"]] = c
    ranked = sorted(best.values(), key=lambda c: (-c["score"], c.get("make") or "", c.get("model") or ""))[:max(1, min(limit, 12))]
    images = await _representative_images([(c.get("make"), c.get("model")) for c in ranked], user)
    for c in ranked:
        c["image"] = images.get(((c.get("make") or "").lower(), (c.get("model") or "").lower()))
    return {"entries": ranked}


@router.get("/encyclopedia/community")
async def encyclopedia_community(make: str, model: str, year_range: str = "", limit: int = 12,
                                 user: dict = Depends(optional_user)):
    """Public community vehicles of a make/model (within the entry's year range when it has one), newest first."""
    limit = max(1, min(limit, 24))
    q = known_filter(user, {"make": {"$regex": f"^{re.escape(make.strip())}$", "$options": "i"},
                            "model": {"$regex": f"^{re.escape(model.strip())}$", "$options": "i"}})
    fields = {"_id": 0, "id": 1, "user_id": 1, "make": 1, "model": 1, "year": 1, "sprite_image": 1, "original_image": 1,
              "user_name": 1, "user_picture": 1, "user_avatar_frame": 1, "created_at": 1}
    docs = await db.car_records.find(q, fields).sort("created_at", -1).limit(500).to_list(500)
    bounds = _year_bounds(year_range)
    if bounds:
        def in_range(d):
            m = re.search(r"(?:19|20)\d{2}", str(d.get("year") or ""))
            return bool(m) and bounds[0] <= int(m.group()) <= bounds[1]
        docs = [d for d in docs if in_range(d)]
    return {"vehicles": docs[:limit], "total": len(docs)}


@router.get("/encyclopedia/{key}")
async def get_encyclopedia_entry(key: str, user: dict = Depends(optional_user)):
    doc = await db.vehicle_info.find_one({"key": key}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Entry not found")
    doc["trim"] = _display_trim(doc)
    doc.pop("trim_key", None)
    doc["variant"] = _variant(doc)
    doc["spotted_by"] = await _spotted_by(user, doc.get("make"), doc.get("model"))
    doc["toy"] = doc["variant"] == "toy"
    return doc
