"""Shared multi-select category-filter parsing for vehicle listings.

Category filters accept comma-separated ids (multi-select). Semantics:
  * OR within a group (match any selected value)
  * AND across groups
  * "all" (and empty) is ignored
  * "__any__" means the field is present / non-empty
"""


def split_multi(val):
    """Parse a comma-separated filter value into a clean list of ids."""
    return [v.strip() for v in (val or "").split(",") if v.strip() and v.strip() != "all"]


def type_cond(types):
    """Build a vehicle_type match condition for one or more type ids."""
    conds = []
    for t in types:
        if t == "Car":
            # Legacy records predate vehicle_type; treat missing/null as Car.
            conds.append({"$or": [
                {"vehicle_type": "Car"},
                {"vehicle_type": None},
                {"vehicle_type": {"$exists": False}},
            ]})
        else:
            conds.append({"vehicle_type": t})
    if not conds:
        return None
    return conds[0] if len(conds) == 1 else {"$or": conds}


def rarity_cond(tiers):
    """Match records whose AI rarity score falls in any selected tier (diecast excluded)."""
    from services.rarity import TIER_RANGES
    ranges = [TIER_RANGES[t] for t in tiers if t in TIER_RANGES]
    if not ranges:
        return None
    return {"$and": [
        {"vehicle_type": {"$ne": "Diecast"}},
        {"$or": [{"rarity_score": {"$gte": lo, "$lte": hi}} for lo, hi in ranges]},
    ]}


def apply_vehicle_filters(query, and_conds, *, skip=None, type="", trait="", livery="",
                          color="", trim="", style="", rarity=""):
    """Mutate `query` / `and_conds` in place with multi-select category filters.

    `skip` names one group ("type" | "trait" | "paint" | "trim" | "style") to
    leave out — used for live facet counts so a group's own selections don't
    constrain its own option counts.
    """
    if skip != "type":
        tc = type_cond(split_multi(type))
        if tc:
            and_conds.append(tc)

    if skip != "trait":
        traits = split_multi(trait)
        if traits:
            query["traits"] = {"$exists": True, "$ne": []} if "__any__" in traits else {"$in": traits}

    # Livery + colour form one logical "paint" group -> OR across both.
    if skip != "paint":
        liveries = split_multi(livery)
        colors = split_multi(color)
        paint_or = []
        if liveries:
            paint_or.append({"livery": {"$nin": [None, ""]}} if "__any__" in liveries
                            else {"livery": {"$in": liveries}})
        if colors:
            paint_or.append({"color": {"$in": colors}})
        if len(paint_or) == 1:
            query.update(paint_or[0])
        elif len(paint_or) > 1:
            and_conds.append({"$or": paint_or})

    if skip != "trim":
        trims = split_multi(trim)
        if trims:
            query["trim"] = {"$nin": [None, ""]} if "__any__" in trims else {"$in": trims}

    if skip != "style":
        styles = split_multi(style)
        if "technical" in styles:  # one Technical filter covers all its looks
            from services.styles import TECHNICAL_IDS
            styles = [x for x in styles if x != "technical"] + list(TECHNICAL_IDS)
        if styles:
            query["art_style"] = {"$in": styles}
            query["sprite_image"] = {"$nin": [None, ""]}

    if skip != "rarity":
        rc = rarity_cond(split_multi(rarity))
        if rc:
            and_conds.append(rc)


def facet_match(base, *, skip, type="", trait="", livery="", color="", trim="", style="", rarity=""):
    """Return a $match dict = base filters + every active group except `skip`."""
    match = dict(base)
    and_conds = []
    apply_vehicle_filters(match, and_conds, skip=skip, type=type, trait=trait,
                          livery=livery, color=color, trim=trim, style=style, rarity=rarity)
    if and_conds:
        existing = match.get("$and")
        match["$and"] = (existing or []) + and_conds
    return match


def facet_key(skip, q="", type="", trait="", livery="", color="", trim="", style="", rarity=""):
    """Stable cache-key suffix capturing the facet inputs (own group excluded)."""
    groups = {"type": type, "trait": trait, "paint": f"{livery}|{color}", "trim": trim, "style": style,
              "rarity": rarity}
    parts = [f"q={(q or '').strip().lower()}"]
    for g, v in groups.items():
        if g == skip:
            continue
        v = (v or "").strip().lower()
        if v and v not in ("all", "|"):
            parts.append(f"{g}={v}")
    return ":".join(parts)
