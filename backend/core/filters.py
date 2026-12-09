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


def apply_vehicle_filters(query, and_conds, *, type="", trait="", livery="",
                          color="", trim="", style=""):
    """Mutate `query` / `and_conds` in place with multi-select category filters."""
    tc = type_cond(split_multi(type))
    if tc:
        and_conds.append(tc)

    traits = split_multi(trait)
    if traits:
        query["traits"] = {"$exists": True, "$ne": []} if "__any__" in traits else {"$in": traits}

    # Livery + colour form one logical "paint" group -> OR across both.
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

    trims = split_multi(trim)
    if trims:
        query["trim"] = {"$nin": [None, ""]} if "__any__" in trims else {"$in": trims}

    styles = split_multi(style)
    if styles:
        query["art_style"] = {"$in": styles}
        query["sprite_image"] = {"$nin": [None, ""]}
