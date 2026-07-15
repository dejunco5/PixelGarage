"""Badge definitions and evaluation from a user's scanned car records."""

BADGES = [
    {"id": "first_scan", "name": "First Contact", "description": "Scan your first vehicle.", "icon": "Sparkles", "tier": "bronze"},
    {"id": "scans_5", "name": "Getting Started", "description": "Scan 5 vehicles.", "icon": "Car", "tier": "bronze"},
    {"id": "scans_10", "name": "Enthusiast", "description": "Scan 10 vehicles.", "icon": "Gauge", "tier": "silver"},
    {"id": "scans_25", "name": "Collector", "description": "Scan 25 vehicles.", "icon": "Trophy", "tier": "gold"},
    {"id": "scans_50", "name": "Curator", "description": "Scan 50 vehicles.", "icon": "Crown", "tier": "platinum"},
    {"id": "unique_10", "name": "Full Garage", "description": "Collect 10 unique models.", "icon": "Warehouse", "tier": "gold"},
    {"id": "brand_loyalist", "name": "Brand Loyalist", "description": "Scan 3+ vehicles of the same make.", "icon": "Heart", "tier": "silver"},
    {"id": "exotic_hunter", "name": "Exotic Hunter", "description": "Scan an exotic supercar.", "icon": "Flame", "tier": "gold"},
    {"id": "german_engineering", "name": "German Engineering", "description": "Scan 3 different German marques.", "icon": "Cog", "tier": "silver"},
    {"id": "jdm_legend", "name": "JDM Legend", "description": "Scan 3 different Japanese marques.", "icon": "Zap", "tier": "silver"},
    {"id": "electric_pioneer", "name": "Electric Pioneer", "description": "Scan an EV brand.", "icon": "BatteryCharging", "tier": "silver"},
    {"id": "all_terrain", "name": "All-Terrain", "description": "Collect 4+ different vehicle types.", "icon": "Compass", "tier": "gold"},
]

EXOTIC = {"ferrari", "lamborghini", "mclaren", "bugatti", "aston martin", "bentley",
          "rolls-royce", "rolls royce", "maserati", "porsche", "koenigsegg", "pagani", "lotus"}
GERMAN = {"bmw", "mercedes-benz", "mercedes", "audi", "porsche", "volkswagen", "vw", "opel", "smart", "maybach"}
JDM = {"toyota", "nissan", "honda", "mazda", "subaru", "mitsubishi", "lexus", "acura", "infiniti", "suzuki", "isuzu", "daihatsu"}
EV = {"tesla", "rivian", "lucid", "polestar", "byd", "nio"}


def _norm(v):
    return (v or "").strip().lower()


def evaluate_badges(records):
    """records: dicts with 'make', 'model', optional 'vehicle_type'. Returns earned badge ids."""
    # A record counts as a vehicle if it has a known make OR a known vehicle_type
    # (covers legacy car records that predate vehicle_type, and branded-unknown vehicles).
    known = [
        r for r in records
        if _norm(r.get("make")) not in ("", "unknown")
        or _norm(r.get("vehicle_type")) not in ("", "none", "unknown", "n/a")
    ]
    n = len(known)
    earned = set()

    if n >= 1:
        earned.add("first_scan")
    if n >= 5:
        earned.add("scans_5")
    if n >= 10:
        earned.add("scans_10")
    if n >= 25:
        earned.add("scans_25")
    if n >= 50:
        earned.add("scans_50")

    unique_models = {(_norm(r.get("make")), _norm(r.get("model"))) for r in known}
    if len(unique_models) >= 10:
        earned.add("unique_10")

    make_counts = {}
    for r in known:
        m = _norm(r.get("make"))
        make_counts[m] = make_counts.get(m, 0) + 1
    if any(c >= 3 for c in make_counts.values()):
        earned.add("brand_loyalist")

    makes = set(make_counts.keys())
    if makes & EXOTIC:
        earned.add("exotic_hunter")
    if len(makes & GERMAN) >= 3:
        earned.add("german_engineering")
    if len(makes & JDM) >= 3:
        earned.add("jdm_legend")
    if makes & EV:
        earned.add("electric_pioneer")

    vtypes = set()
    for r in known:
        vt = _norm(r.get("vehicle_type"))
        if vt in ("", "none", "unknown"):
            vt = "car" if _norm(r.get("make")) not in ("", "unknown") else ""
        if vt and vt != "other":
            vtypes.add(vt)
    if len(vtypes) >= 4:
        earned.add("all_terrain")

    return earned
