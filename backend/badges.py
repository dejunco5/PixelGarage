"""Badge definitions and evaluation from a user's scanned records and routes."""
from datetime import datetime, timezone
from collections import Counter

from services.vehicle_types import is_fictional, is_toy

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

from holidays import HOLIDAY_MAP, active_badge_ids

# ---- Marque groups -----------------------------------------------------------
EXOTIC = {"ferrari", "lamborghini", "mclaren", "bugatti", "aston martin", "bentley",
          "rolls-royce", "rolls royce", "maserati", "porsche", "koenigsegg", "pagani", "lotus"}
GERMAN = {"bmw", "mercedes-benz", "mercedes", "audi", "porsche", "volkswagen", "vw", "opel", "smart", "maybach"}
JDM = {"toyota", "nissan", "honda", "mazda", "subaru", "mitsubishi", "lexus", "acura", "infiniti", "suzuki", "isuzu", "daihatsu"}
EV = {"tesla", "rivian", "lucid", "polestar", "byd", "nio"}
AMERICAN = {"ford", "chevrolet", "chevy", "dodge", "jeep", "cadillac", "gmc", "chrysler",
            "tesla", "ram", "buick", "lincoln", "pontiac"}
ITALIAN = {"ferrari", "lamborghini", "maserati", "alfa romeo", "fiat", "lancia", "pagani", "abarth"}
BRITISH = {"aston martin", "bentley", "rolls-royce", "rolls royce", "jaguar", "land rover",
           "mini", "lotus", "mclaren", "triumph", "mg", "vauxhall"}
FRENCH = {"renault", "peugeot", "citroen", "citroën", "bugatti", "ds", "alpine"}
KOREAN = {"hyundai", "kia", "genesis", "ssangyong", "daewoo"}
SWEDISH = {"volvo", "saab", "koenigsegg", "polestar"}

_TIER4 = ["bronze", "silver", "gold", "platinum"]

# ---- Build the badge catalogue ----------------------------------------------
BADGES = []


def _add(bid, name, desc, icon, tier):
    BADGES.append({"id": bid, "name": name, "description": desc, "icon": icon, "tier": tier})


# Scan milestones
_SCAN = [
    (1, "first_scan", "First Contact", "Sparkles", "bronze"),
    (5, "scans_5", "Getting Started", "Car", "bronze"),
    (10, "scans_10", "Enthusiast", "Gauge", "silver"),
    (25, "scans_25", "Collector", "Trophy", "gold"),
    (50, "scans_50", "Curator", "Crown", "platinum"),
    (75, "scans_75", "Archivist", "Layers", "platinum"),
    (100, "scans_100", "Centurion", "Medal", "diamond"),
    (150, "scans_150", "Obsessed", "Flame", "diamond"),
    (200, "scans_200", "Vehicle Whisperer", "Star", "diamond"),
    (250, "scans_250", "Living Legend", "Rocket", "diamond"),
    (500, "scans_500", "Hall of Famer", "Crown", "diamond"),
]
for t, bid, name, icon, tier in _SCAN:
    d = "Scan your first vehicle." if t == 1 else f"Scan {t} vehicles."
    _add(bid, name, d, icon, tier)

# Per-vehicle-type (tiered)
_TYPES = [
    ("car", "Car", "car", "cars", "CarFront", [1, 10, 25, 50]),
    ("motorcycle", "Motorcycle", "motorcycle", "motorcycles", "Bike", [1, 5, 15]),
    ("scooter", "Scooter", "scooter", "scooters", "Zap", [1, 5, 15]),
    ("bicycle", "Bicycle", "bicycle", "bicycles", "Bike", [1, 5, 15]),
    ("truck", "Truck", "truck", "trucks", "Truck", [1, 5, 15]),
    ("boat", "Boat", "boat", "boats", "Ship", [1, 5, 15]),
    ("utility", "Utility", "utility vehicle", "utility vehicles", "Forklift", [1, 5, 15]),
    ("recreation", "Recreation", "recreational vehicle", "recreational vehicles", "Mountain", [1, 5, 15]),
    ("other", "Oddball", "oddball ride", "oddball rides", "Shapes", [1, 5, 10]),
    ("aircraft", "Aircraft", "aircraft", "aircraft", "Plane", [1, 5, 15]),
    ("train", "Train", "train", "trains", "TrainFront", [1, 3]),
    ("spacecraft", "Spacecraft", "spacecraft", "spacecraft", "Rocket", [1, 3]),
    ("bus", "Bus", "bus", "buses", "Bus", [1, 5]),
    ("van", "Van", "van", "vans", "Caravan", [1, 5]),
    ("tractor", "Tractor", "tractor", "tractors", "Tractor", [1, 5]),

]
# Toy and Fictional are labels on top of a real type: own badge tracks, but not
# true types (no Master of All Machines / diversity credit). "diecast" id kept for earned badges.
_SUBTYPES = [
    ("diecast", "Toy", "toy", "toys", "ToyBrick", [1, 5, 15, 30]),
    ("fictional", "Fictional", "fictional vehicle", "fictional vehicles", "Clapperboard", [1, 3]),
]
_TIER_NAMES = ["Spotter", "Collector", "Fanatic", "Legend"]
for key, base, sing, plur, icon, thresholds in _TYPES + _SUBTYPES:
    for i, t in enumerate(thresholds):
        d = f"Scan your first {sing}." if t == 1 else f"Scan {t} {plur}."
        _add(f"type_{key}_{t}", f"{base} {_TIER_NAMES[i]}", d, icon, _TIER4[i])

# Diversity
_add("unique_5", "Budding Collection", "Collect 5 unique models.", "Boxes", "bronze")
_add("unique_10", "Full Garage", "Collect 10 unique models.", "Warehouse", "silver")
_add("unique_25", "Serious Collection", "Collect 25 unique models.", "Layers", "gold")
_add("unique_50", "Encyclopedic", "Collect 50 unique models.", "Boxes", "diamond")
_add("makes_5", "Brand Explorer", "Collect 5 different makes.", "Shapes", "bronze")
_add("makes_10", "Brand Connoisseur", "Collect 10 different makes.", "Palette", "silver")
_add("makes_25", "Marque Master", "Collect 25 different makes.", "Palette", "diamond")
_add("all_terrain", "All-Terrain", "Collect 4+ different vehicle types.", "Compass", "gold")
_add("types_8", "Jack of All Rides", "Collect 8+ different vehicle types.", "Globe", "platinum")
_add("types_all", "Master of All Machines", f"Collect all {len(_TYPES)} vehicle types.", "Crown", "diamond")

# Brands / marques
_add("exotic_hunter", "Exotic Hunter", "Scan an exotic supercar.", "Flame", "gold")
_add("exotic_5", "Supercar Squad", "Scan 5 exotic supercars.", "Flame", "diamond")
_add("german_engineering", "German Engineering", "Scan 3 different German marques.", "Cog", "silver")
_add("jdm_legend", "JDM Legend", "Scan 3 different Japanese marques.", "Zap", "silver")
_add("electric_pioneer", "Electric Pioneer", "Scan an EV brand.", "BatteryCharging", "silver")
_add("american_muscle", "American Muscle", "Scan 3 different American marques.", "Star", "silver")
_add("italian_stallion", "Italian Stallion", "Scan an Italian marque.", "Flame", "silver")
_add("british_class", "British Class", "Scan a British marque.", "Crown", "silver")
_add("french_flair", "French Flair", "Scan a French marque.", "Sparkles", "silver")
_add("korean_value", "Korean Wave", "Scan a Korean marque.", "Gauge", "bronze")
_add("swedish_safety", "Swedish Safety", "Scan a Swedish marque.", "Shield", "bronze")
_add("brand_loyalist", "Brand Loyalist", "Scan 3+ vehicles of the same make.", "Heart", "silver")
_add("brand_devotee", "Brand Devotee", "Scan 5+ vehicles of the same make.", "Heart", "gold")
_add("brand_superfan", "Brand Superfan", "Scan 10+ vehicles of the same make.", "Heart", "diamond")

# Routes
_add("first_route", "Ignition", "Log your first route.", "Route", "bronze")
_add("routes_5", "Frequent Driver", "Log 5 routes.", "Route", "silver")
_add("routes_10", "Road Regular", "Log 10 routes.", "Navigation", "gold")
_add("routes_25", "Route Master", "Log 25 routes.", "Navigation", "diamond")
_add("dist_10", "Warmed Up", "Drive 10 km total.", "Milestone", "bronze")
_add("dist_50", "Getting Places", "Drive 50 km total.", "Milestone", "silver")
_add("dist_100", "Century Club", "Drive 100 km total.", "Gauge", "gold")
_add("dist_500", "Long Hauler", "Drive 500 km total.", "Fuel", "platinum")
_add("dist_1000", "Odometer Legend", "Drive 1,000 km total.", "Fuel", "diamond")
_add("road_tripper", "Road Tripper", "Log a single route of 100 km or more.", "Flag", "gold")
_add("day_tripper", "Day Tripper", "Log a single route of 25 km or more.", "Flag", "silver")
_add("route_recorded", "Live Wire", "Record a route live with GPS.", "Radio", "bronze")
_add("route_drawn", "Cartographer", "Plot a route by hand on the map.", "MousePointerClick", "bronze")
_add("route_imported", "Data Driver", "Import a route from a GPX file.", "Upload", "silver")
_add("route_vehicle", "Matched Set", "Attach a vehicle to a route.", "Key", "bronze")
_add("same_car_3", "Faithful Steed", "Drive the same vehicle on 3+ routes.", "Repeat", "gold")
_add("weather_rain", "Rain or Shine", "Drive a route in the rain.", "CloudRain", "silver")
_add("weather_snow", "Snow Driver", "Drive a route in the snow.", "Snowflake", "gold")
_add("weather_clear", "Blue Skies", "Drive a route under clear skies.", "CloudSun", "bronze")

# Location
_add("first_located", "You Are Here", "Save your first located scan.", "MapPin", "bronze")
_add("places_3", "Wanderer", "Scan in 3 different places.", "Map", "silver")
_add("places_5", "Explorer", "Scan in 5 different places.", "Compass", "gold")
_add("places_10", "Voyager", "Scan in 10 different places.", "Navigation", "platinum")
_add("globetrotter", "Globetrotter", "Scan in 20 different places.", "Globe", "diamond")

# Streaks / time-of-day
_add("streak_3", "On a Roll", "Scan on 3 days in a row.", "CalendarCheck", "silver")
_add("streak_7", "Week Streak", "Scan on 7 days in a row.", "CalendarCheck", "gold")
_add("streak_30", "Unstoppable", "Scan on 30 days in a row.", "Flame", "diamond")
_add("night_owl", "Night Owl", "Scan a vehicle after midnight.", "Moon", "silver")
_add("early_bird", "Early Bird", "Scan a vehicle at dawn.", "Sunrise", "silver")

# Color rainbow
_add("rainbow_5", "Colour Splash", "Collect vehicles in 5 different colours.", "Palette", "silver")
_add("rainbow_10", "Full Spectrum", "Collect vehicles in 10 different colours.", "Palette", "diamond")

# Liveries (branded/service paint schemes — U-Haul, FedEx, Police, etc.)
_add("livery_1", "Spotter's Eye", "Collect a vehicle with a distinct livery.", "Sparkles", "bronze")
_add("livery_5", "Brand Spotter", "Collect 5 liveried vehicles.", "Shapes", "silver")
_add("livery_10", "Livery Hunter", "Collect 10 liveried vehicles.", "Flame", "gold")
_add("livery_distinct_5", "Brand Bonanza", "Collect 5 different liveries.", "Palette", "diamond")

# Traits (vehicle character tags)
_add("trait_first", "Character Study", "Tag a vehicle with traits.", "Sparkles", "bronze")
_add("trait_variety_5", "Trait Hunter", "Collect vehicles spanning 5 different traits.", "Shapes", "silver")
_add("trait_variety_10", "Trait Collector", "Collect vehicles spanning 10 different traits.", "Boxes", "gold")
_add("trait_variety_15", "Trait Curator", "Collect vehicles spanning 15 different traits.", "Medal", "diamond")

# Art styles — earned by rendering a vehicle's AI artwork in each style / variety.
_add("first_art", "First Brushstroke", "Render your first piece of AI artwork.", "Sparkles", "bronze")
_ART_STYLE_BADGES = [
    ("pixel_art", "Pixel Pusher", "Render artwork in the Pixel Art style.", "Grid3x3"),
    ("watercolour", "Watercolourist", "Render artwork in the Watercolour style.", "Droplet"),
    ("comic_ink", "Inkslinger", "Render artwork in the Comic Ink style.", "Brush"),
    ("oil_painting", "Old Master", "Render artwork in the Oil Painting style.", "Palette"),
    ("synthwave", "Neon Dreamer", "Render artwork in the Synthwave style.", "Zap"),
    ("pencil_sketch", "Sketch Artist", "Render artwork in the Pencil Sketch style.", "Pencil"),
    ("papercraft", "Paper Cutter", "Render artwork in the Papercraft style.", "Scissors"),
    ("low_poly", "Polygon Pusher", "Render artwork in the Low Poly style.", "Triangle"),
    ("pop_art", "Pop Artist", "Render artwork in the Pop Art style.", "LayoutGrid"),
    ("custom", "Through Your Lens", "Render artwork from your own reference image.", "Wand2"),
]
from services.styles import STYLE_GROUPS as _STYLE_GROUPS, STYLES as _STYLES
for _sid, _sname, _sdesc, _sicon in _ART_STYLE_BADGES:
    _add(f"style_{_sid}", _sname, _sdesc, _sicon, "bronze")
# Per-look Technical badges: earned once a look has ever been rendered.
_TECHNICAL_LOOK_BADGES = [
    ("blueprint", "Draughtsman", "Render artwork in the Technical Blueprint look.", "Ruler"),
    ("technical_cutaway", "Under the Hood", "Render artwork in the Technical Cutaway look.", "Cog"),
    ("exploded_view", "Some Assembly Required", "Render artwork in the Technical Exploded View look.", "Puzzle"),
    ("xray_view", "X-Ray Vision", "Render artwork in the Technical X-Ray View look.", "Eye"),
    ("patent_drawing", "Patent Pending", "Render artwork in the Technical Patent Drawing look.", "Stamp"),
]
for _sid, _sname, _sdesc, _sicon in _TECHNICAL_LOOK_BADGES:
    _add(f"style_{_sid}", _sname, _sdesc, _sicon, "bronze")
# Phase 22 per-look badges (look id, badge name, icon).
_NEW_LOOK_BADGES = [
    ("tattoo_flash", "Flash Sheet", "Swords"), ("sunday_funnies", "Funny Pages", "Laugh"),
    ("claymation", "Clay Modeller", "Hand"), ("woodcut_print", "Block Printer", "Axe"),
    ("wood_burn", "Pyrographer", "FlameKindling"), ("scrimshaw", "Old Salt", "Anchor"),
    ("stone_relief", "Set in Stone", "Landmark"), ("brick_build", "Brick by Brick", "Blocks"),
    ("vintage_brochure", "Showroom Classic", "BookOpen"), ("embroidered_patch", "Club Patch", "Shirt"),
    ("travel_poster", "Grand Tourer", "Sunset"), ("diecast_toy", "Scale Model", "Package"),
    ("stained_glass", "Glass Act", "Hexagon"), ("graffiti", "Street Artist", "SprayCan"),
]
for _sid, _sname, _sicon in _NEW_LOOK_BADGES:
    _add(f"style_{_sid}", _sname, f"Render artwork in the {_STYLES[_sid]['label']} look.", _sicon, "bronze")
# Gold group badges: every look in the group rendered (style_<group id>; Technical keeps style_technical).
STYLE_GROUP_GOLDS = {}
for _g in _STYLE_GROUPS:
    if _g["badge"]:
        _gname, _gicon, *_gdesc = _g["badge"]
        _add(f"style_{_g['id']}", _gname, _gdesc[0] if _gdesc else f"Render artwork in every {_g['label']} look.", _gicon, "gold")
        STYLE_GROUP_GOLDS[f"style_{_g['id']}"] = {f"style_{sid}" for sid in _g["looks"]}
# Style variety counts distinct style groups (Pixel Art and Low-Poly 3D are both Digital).
_ART_STYLE_IDS = [g["id"] for g in _STYLE_GROUPS]


def _style_group(sid):
    return _STYLES[sid]["group"] if sid in _STYLES else None


_add("styles_3", "Mixed Media", "Render artwork in 3 different style groups.", "Shapes", "bronze")
_add("styles_5", "Style Explorer", "Render artwork in 5 different style groups.", "Boxes", "silver")
_add("styles_all", "Master of All Styles", f"Render artwork in all {len(_ART_STYLE_IDS)} style groups.", "Crown", "diamond")
# Every art-style badge is kept once earned (never revoked by re-renders or rule changes).
STYLE_BADGE_IDS = {b["id"] for b in BADGES if b["id"].startswith("style_") or b["id"].startswith("styles_")} | {"first_art"}


def with_style_golds(earned):
    """Add each group gold whose per-look badges are all earned (covers badges earned before the golds existed)."""
    return set(earned) | {gold for gold, looks in STYLE_GROUP_GOLDS.items() if looks <= set(earned)}

# Ownership
_add("owner_1", "It's Mine!", "Mark a vehicle as owned.", "KeyRound", "bronze")
_add("fleet_5", "Fleet Owner", "Own 5 vehicles.", "Warehouse", "gold")
_add("fleet_10", "Motor Pool", "Own 10 vehicles.", "Warehouse", "diamond")

# Generations of a single model
_add("gen_2", "Bloodline", "Collect 2 generations of the same make & model.", "GitBranch", "silver")
_add("gen_3", "Dynasty", "Collect 3 generations of the same make & model.", "Layers", "gold")
_add("gen_4", "Full Lineage", "Collect 4 generations of the same make & model.", "Dna", "diamond")

# Secret / easter-egg
_add("secret_petrol_sparks", "Petrol & Sparks", "Collect both an EV and an exotic supercar.", "Zap", "gold")
_add("secret_land_sea_air", "Land, Sea & Air", "Collect a road vehicle, a boat, and something that flies.", "Globe", "platinum")
_add("secret_weatherproof", "Weatherproof", "Drive routes in 3 different weather conditions.", "CloudSun", "diamond")
_add("garage_whisperer", "Garage Whisperer", "Warm up the garage from the home banner.", "Wrench", "gold")
_add("holiday_hunter", "Holiday Hunter", "Complete a holiday hunt.", "PartyPopper", "gold")
_add("spotlight_spotter", "Spotlight Spotter", "Scan a featured Vehicle of the Week.", "Star", "gold")

# Seasonal
_add("weekend_warrior", "Weekend Warrior", "Scan a vehicle on a weekend.", "CalendarDays", "bronze")
_add("holiday_spirit", "Holiday Spirit", "Scan a vehicle in December.", "Gift", "silver")
_add("new_year_rides", "New Year, New Rides", "Scan a vehicle in January.", "Sparkles", "silver")

# Holidays (earned by scanning during a specific holiday's activation window)
_HOLIDAY_BADGES = [
    ("lunar", "Year of the Ride", "Sparkles"),
    ("diwali", "Festival of Lights", "Flame"),
    ("muertos", "Marigold Cruiser", "Flower"),
    ("christmas", "Sleigh Ride", "Gift"),
    ("eid", "Crescent Cruiser", "Moon"),
    ("hanami", "Blossom Drive", "Flower"),
    ("aprilfools", "Prankster's Parade", "PartyPopper"),
    ("carnival", "Carnival Convoy", "PartyPopper"),
    ("oktoberfest", "Autobahn Fest", "Beer"),
    ("kwanzaa", "Heritage Highway", "Flame"),
    ("halloween", "Haunted Hauler", "Ghost"),
    ("holi", "Colour Splash Cruise", "Palette"),
    ("midautumn", "Lantern Run", "Moon"),
    ("midsummer", "Midnight Sun Drive", "Sun"),
    ("nye", "Countdown Cruiser", "PartyPopper"),
    ("stpatricks", "Lucky Lane", "Clover"),
]
for _hid, _hname, _hicon in _HOLIDAY_BADGES:
    _label = HOLIDAY_MAP.get(_hid, {}).get("label", _hname)
    _add(f"hol_{_hid}", _hname, f"Scan a vehicle during {_label}.", _hicon, "gold")
_add("hol_globetrotter", "Globetrotter's Calendar", "Earn 5 different holiday badges.", "Globe", "diamond")

# Daily quests
_add("quest_1", "Quest Novice", "Complete your first daily quest.", "Target", "bronze")
_add("quest_10", "Quest Adept", "Complete 10 daily quests.", "Target", "silver")
_add("quest_25", "Quest Master", "Complete 25 daily quests.", "Crosshair", "gold")
_add("quest_50", "Quest Champion", "Complete 50 daily quests.", "Trophy", "platinum")
_add("quest_100", "Quest Legend", "Complete 100 daily quests.", "Crown", "diamond")

# Daily-quest streak milestones (keepsake — earned on hitting the streak, kept forever)
_add("quest_streak_7", "Streak Keeper", "Keep a 7-day daily-quest streak.", "Flame", "gold")
_add("quest_streak_30", "Streak Legend", "Keep a 30-day daily-quest streak.", "Crown", "diamond")

# Events — hosting
_add("host_1", "Event Host", "Host your first event.", "CalendarPlus", "bronze")
_add("host_5", "Community Organizer", "Host 5 events.", "CalendarDays", "gold")
_add("host_10", "Event Impresario", "Host 10 events.", "CalendarHeart", "diamond")

# Events — check-ins
_add("checkin_1", "I Was There", "Check in to your first event.", "MapPinCheck", "bronze")
_add("checkin_5", "Regular Attendee", "Check in to 5 events.", "MapPin", "silver")
_add("checkin_15", "Scene Fixture", "Check in to 15 events.", "MapPinned", "diamond")
_add("photo_1", "Shutterbug", "Share photos from your first meet.", "Camera", "bronze")
_add("photo_5", "Meet Photographer", "Share photos from 5 meets.", "Images", "silver")
_add("photo_10", "Scene Lens", "Share photos from 10 meets.", "Aperture", "gold")
_add("comment_1", "Conversation Starter", "Post your first comment.", "MessageCircle", "bronze")
_add("comment_25", "Regular", "Post 25 comments.", "MessagesSquare", "silver")
_add("comment_hearts_100", "Community Voice", "Receive 100 hearts on your comments.", "MessageCircleHeart", "gold")


# ---- Evaluation --------------------------------------------------------------
def _norm(v):
    return (v or "").strip().lower()


def _parse_dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def _resolve_zone(tz):
    """Resolve a saved IANA timezone name to a tzinfo, falling back to UTC.
    Time-based badges (night_owl, early_bird, weekend, holiday windows) must be
    judged in the spotter's local time, not server UTC."""
    if tz and ZoneInfo is not None:
        try:
            return ZoneInfo(tz)
        except Exception:
            pass
    return timezone.utc


def _to_local(d, zone):
    """Convert a parsed timestamp to the user's local zone. created_at/spotted_at
    are stored as UTC; a naive value is assumed UTC for safety."""
    if d is None:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(zone)


def _weather_cat(w):
    if not w:
        return None
    label = _norm(w.get("label"))
    icon = _norm(w.get("icon"))
    if "snow" in label:
        return "snow"
    if "rain" in label or "drizzle" in label or "shower" in label:
        return "rain"
    if "clear" in label or icon == "sun":
        return "clear"
    if "cloud" in label or "fog" in label or "overcast" in label:
        return "cloud"
    return "other"


def _longest_streak(dates):
    if not dates:
        return 0
    days = sorted({d.toordinal() for d in dates})
    best = run = 1
    for i in range(1, len(days)):
        run = run + 1 if days[i] == days[i - 1] + 1 else 1
        best = max(best, run)
    return best


def _local_collect_dates(records, zone):
    """Local calendar days with at least one collected, identified vehicle (the streak_3/7/30 rule)."""
    return {d.date() for d in (_to_local(_parse_dt(r.get("created_at")), zone) for r in _known_records(records)) if d}


def spotting_streak(records, tz=None, now=None):
    """{current, best, today_done} over collected records (caller passes collected != False only).
    current = run ending today or yesterday (local day); best = the same longest run the badges use."""
    zone = _resolve_zone(tz)
    days = _local_collect_dates(records, zone)
    today = (now or datetime.now(timezone.utc)).astimezone(zone).date()
    start = today if today in days else today.fromordinal(today.toordinal() - 1)
    current = 0
    while start.fromordinal(start.toordinal() - current) in days:
        current += 1
    return {"current": current, "best": _longest_streak(days), "today_done": today in days}


def _known_records(records):
    return [
        r for r in records
        if _norm(r.get("make")) not in ("", "unknown")
        or _norm(r.get("vehicle_type")) not in ("", "none", "unknown", "n/a")
    ]


def _scan_badges(n):
    return {bid for t, bid, *_ in _SCAN if n >= t}


def _is_subtype(r):
    return is_toy(r) or is_fictional(r)


def _real_records(known):
    """`known` minus toy and fictional entries, for badges/XP that measure real-world
    collecting depth (types, make/model diversity, marque clubs) — toys and fictional
    vehicles get their own badge tracks instead (see _SUBTYPES)."""
    return [r for r in known if not _is_subtype(r)]


def _subtype_badges(known):
    counts = {"diecast": sum(1 for r in known if is_toy(r)),
              "fictional": sum(1 for r in known if is_fictional(r))}
    return {f"type_{key}_{t}" for key, *_x, thresholds in _SUBTYPES
            for t in thresholds if counts[key] >= t}


def _type_counts(known):
    counts = Counter()
    for r in known:
        vt = _norm(r.get("vehicle_type"))
        if vt in ("", "none", "unknown", "n/a"):
            vt = "car" if _norm(r.get("make")) not in ("", "unknown") else ""
        if vt:
            counts[vt] += 1
    return counts


def _type_badges(type_counts):
    earned = set()
    for key, _b, _s, _p, _i, thresholds in _TYPES:
        for t in thresholds:
            if type_counts.get(key, 0) >= t:
                earned.add(f"type_{key}_{t}")

    distinct_types = set(type_counts.keys())
    if len(distinct_types - {"other"}) >= 4:
        earned.add("all_terrain")
    if len(distinct_types) >= 8:
        earned.add("types_8")
    if len(distinct_types) >= len(_TYPES):
        earned.add("types_all")
    return earned


def _diversity_badges(known):
    earned = set()
    unique_models = {(_norm(r.get("make")), _norm(r.get("model"))) for r in known}
    for threshold, bid in ((5, "unique_5"), (10, "unique_10"), (25, "unique_25"), (50, "unique_50")):
        if len(unique_models) >= threshold:
            earned.add(bid)
    return earned


def _make_badges(make_counts, makes):
    earned = set()
    for threshold, bid in ((5, "makes_5"), (10, "makes_10"), (25, "makes_25")):
        if len(makes) >= threshold:
            earned.add(bid)

    if makes & EXOTIC:
        earned.add("exotic_hunter")
    if sum(make_counts[m] for m in makes & EXOTIC) >= 5:
        earned.add("exotic_5")
    if len(makes & GERMAN) >= 3:
        earned.add("german_engineering")
    if len(makes & JDM) >= 3:
        earned.add("jdm_legend")
    if makes & EV:
        earned.add("electric_pioneer")
    if len(makes & AMERICAN) >= 3:
        earned.add("american_muscle")
    if makes & ITALIAN:
        earned.add("italian_stallion")
    if makes & BRITISH:
        earned.add("british_class")
    if makes & FRENCH:
        earned.add("french_flair")
    if makes & KOREAN:
        earned.add("korean_value")
    if makes & SWEDISH:
        earned.add("swedish_safety")

    top = max(make_counts.values()) if make_counts else 0
    if top >= 3:
        earned.add("brand_loyalist")
    if top >= 5:
        earned.add("brand_devotee")
    if top >= 10:
        earned.add("brand_superfan")
    return earned


def _location_badges(known):
    earned = set()
    located = [r for r in known if r.get("lat") is not None and r.get("lng") is not None]
    if located:
        earned.add("first_located")
    places = {(round(r["lat"], 1), round(r["lng"], 1)) for r in located}
    for threshold, bid in ((3, "places_3"), (5, "places_5"), (10, "places_10"), (20, "globetrotter")):
        if len(places) >= threshold:
            earned.add(bid)
    return earned


def _color_badges(known):
    earned = set()
    colors = {_norm(r.get("color")) for r in known if _norm(r.get("color")) not in ("", "unknown", "n/a", "none")}
    if len(colors) >= 5:
        earned.add("rainbow_5")
    if len(colors) >= 10:
        earned.add("rainbow_10")
    return earned


def _livery_badges(known):
    earned = set()
    liveries = [
        _norm(r.get("livery")) for r in known
        if _norm(r.get("livery")) not in ("", "unknown", "n/a", "none", "null")
    ]
    for threshold, bid in ((1, "livery_1"), (5, "livery_5"), (10, "livery_10")):
        if len(liveries) >= threshold:
            earned.add(bid)
    if len(set(liveries)) >= 5:
        earned.add("livery_distinct_5")
    return earned


def _trait_badges(known):
    earned = set()
    all_traits = set()
    tagged = False
    for r in known:
        ts = [t for t in (r.get("traits") or []) if t]
        if ts:
            tagged = True
            all_traits.update(ts)
    if tagged:
        earned.add("trait_first")
    if len(all_traits) >= 5:
        earned.add("trait_variety_5")
    if len(all_traits) >= 10:
        earned.add("trait_variety_10")
    if len(all_traits) >= 15:
        earned.add("trait_variety_15")
    return earned


def _ownership_badges(known):
    earned = set()
    owned_n = sum(1 for r in known if r.get("owned"))
    for threshold, bid in ((1, "owner_1"), (5, "fleet_5"), (10, "fleet_10")):
        if owned_n >= threshold:
            earned.add(bid)
    return earned


def _time_badges(known, zone=timezone.utc):
    earned = set()
    dts = [d for d in (_to_local(_parse_dt(r.get("created_at")), zone) for r in known) if d]
    for d in dts:
        if d.hour < 5:
            earned.add("night_owl")
        if 5 <= d.hour < 8:
            earned.add("early_bird")
        if d.weekday() >= 5:
            earned.add("weekend_warrior")
        if d.month == 12:
            earned.add("holiday_spirit")
        if d.month == 1:
            earned.add("new_year_rides")
    streak = _longest_streak(_local_collect_dates(known, zone))
    for threshold, bid in ((3, "streak_3"), (7, "streak_7"), (30, "streak_30")):
        if streak >= threshold:
            earned.add(bid)
    return earned


def _route_badges(routes):
    """Returns (earned set, weather-category set)."""
    earned = set()
    for threshold, bid in ((1, "first_route"), (5, "routes_5"), (10, "routes_10"), (25, "routes_25")):
        if len(routes) >= threshold:
            earned.add(bid)

    total_km = sum((r.get("distance_km") or 0) for r in routes)
    for threshold, bid in ((10, "dist_10"), (50, "dist_50"), (100, "dist_100"), (500, "dist_500"), (1000, "dist_1000")):
        if total_km >= threshold:
            earned.add(bid)

    max_km = max((r.get("distance_km") or 0) for r in routes) if routes else 0
    if max_km >= 100:
        earned.add("road_tripper")
    if max_km >= 25:
        earned.add("day_tripper")

    sources = {_norm(r.get("source")) for r in routes}
    if "live" in sources:
        earned.add("route_recorded")
    if "manual" in sources:
        earned.add("route_drawn")
    if "gpx" in sources:
        earned.add("route_imported")

    veh_counts = Counter()
    for r in routes:
        v = r.get("vehicle")
        if v and v.get("id"):
            earned.add("route_vehicle")
            veh_counts[v["id"]] += 1
    if veh_counts and max(veh_counts.values()) >= 3:
        earned.add("same_car_3")

    wcats = {c for c in (_weather_cat(r.get("weather")) for r in routes) if c}
    if "rain" in wcats:
        earned.add("weather_rain")
    if "snow" in wcats:
        earned.add("weather_snow")
    if "clear" in wcats:
        earned.add("weather_clear")
    return earned, wcats


def _holiday_badges(known, zone=timezone.utc):
    """Award a holiday badge for any scan whose local date falls in that window."""
    earned = set()
    for r in known:
        d = _to_local(_parse_dt(r.get("created_at")), zone)
        if d:
            earned |= active_badge_ids(d)
    if len(earned) >= 5:
        earned.add("hol_globetrotter")
    return earned


def _quest_badges(quests_completed):
    earned = set()
    for threshold, bid in ((1, "quest_1"), (10, "quest_10"), (25, "quest_25"),
                           (50, "quest_50"), (100, "quest_100")):
        if quests_completed >= threshold:
            earned.add(bid)
    return earned


def _event_badges(events_created, checkins):
    earned = set()
    for threshold, bid in ((1, "host_1"), (5, "host_5"), (10, "host_10")):
        if events_created >= threshold:
            earned.add(bid)
    for threshold, bid in ((1, "checkin_1"), (5, "checkin_5"), (15, "checkin_15")):
        if checkins >= threshold:
            earned.add(bid)
    return earned


def _photo_badges(photo_meets):
    return {bid for threshold, bid in ((1, "photo_1"), (5, "photo_5"), (10, "photo_10")) if photo_meets >= threshold}


def _comment_badges(comments, comment_hearts):
    out = {bid for threshold, bid in ((1, "comment_1"), (25, "comment_25")) if comments >= threshold}
    if comment_hearts >= 100:
        out.add("comment_hearts_100")
    return out


# Rarity-based badges — driven by each vehicle's AI real-world rarity rating.
_add("rarity_legendary_1", "First Legend", "Collect a Legendary-or-rarer vehicle.", "Crown", "gold")
_add("rarity_legendary_3", "Rarity Royalty", "Collect 3 Legendary-or-rarer vehicles.", "Crown", "diamond")
_add("rarity_epic_5", "Epic Collector", "Collect 5 Epic-or-rarer vehicles.", "Sparkles", "diamond")
_add("rarity_only_one", "Treasure Hunter", "Collect a Mythic-rarity vehicle.", "Gem", "gold")
_add("rarity_mythic_3", "Mythic Collector", "Collect 3 Mythic-rarity vehicles.", "Flame", "diamond")
_add("toy_rarity_epic_1", "Chase Piece", "Collect an Epic-or-rarer toy.", "ToyBrick", "gold")
_add("toy_rarity_legendary_1", "Super Treasure", "Collect a Legendary-or-rarer toy.", "Gem", "diamond")

_MYTHIC = ("mythic",)
_LEGENDARY_PLUS = ("legendary", "mythic")
_EPIC_PLUS = ("epic", "legendary", "mythic")


def _tier_count(rarities, tiers):
    return sum(1 for r in (rarities or []) if r and r.get("tier") in tiers)


def _toy_rarity_badges(rarities):
    toys = [r for r in (rarities or []) if r and r.get("kind") == "toy"]
    earned = set()
    if _tier_count(toys, _EPIC_PLUS) >= 1:
        earned.add("toy_rarity_epic_1")
    if _tier_count(toys, _LEGENDARY_PLUS) >= 1:
        earned.add("toy_rarity_legendary_1")
    return earned


def _real_rarities(rarities):
    """Real-vehicle rarities only: toys and fictional vehicles have their own economy."""
    return [r for r in (rarities or []) if r and not r.get("kind")]


def _rarity_badges(rarities):
    earned = set()
    rarities = _real_rarities(rarities)
    if not rarities:
        return earned
    legendary = _tier_count(rarities, _LEGENDARY_PLUS)
    epic_plus = _tier_count(rarities, _EPIC_PLUS)
    mythic = _tier_count(rarities, _MYTHIC)
    if legendary >= 1:
        earned.add("rarity_legendary_1")
    if legendary >= 3:
        earned.add("rarity_legendary_3")
    if epic_plus >= 5:
        earned.add("rarity_epic_5")
    if mythic >= 1:
        earned.add("rarity_only_one")
    if mythic >= 3:
        earned.add("rarity_mythic_3")
    return earned


def _secret_badges(makes, distinct_types, wcats):
    earned = set()
    if (makes & EV) and (makes & EXOTIC):
        earned.add("secret_petrol_sparks")
    land = {"car", "truck", "bus", "van", "motorcycle", "scooter", "bicycle",
            "tractor", "utility", "recreation", "other"}
    air = {"aircraft"}
    if (distinct_types & land) and ("boat" in distinct_types) and (distinct_types & air):
        earned.add("secret_land_sea_air")
    if len(wcats) >= 3:
        earned.add("secret_weatherproof")
    return earned


def _generation_badges(known):
    """Badges for collecting multiple generations of the same make & model."""
    gens = {}
    for r in known:
        mk, md = _norm(r.get("make")), _norm(r.get("model"))
        if mk in ("", "unknown") or md in ("", "unknown"):
            continue
        gr = _norm(r.get("year_range"))
        if not gr:
            continue
        gens.setdefault((mk, md), set()).add(gr)
    max_gens = max((len(v) for v in gens.values()), default=0)
    earned = set()
    if max_gens >= 2:
        earned.add("gen_2")
    if max_gens >= 3:
        earned.add("gen_3")
    if max_gens >= 4:
        earned.add("gen_4")
    return earned


def _rendered_looks(records, looks_used=None):
    """Looks with finished artwork on a collected record, plus every look ever rendered (history)."""
    looks = {sid for sid in (looks_used or []) if sid in _STYLES}
    for r in records:
        if r.get("sprite_status") == "ok" or r.get("sprite_image"):
            sid = _norm(r.get("art_style")) or "pixel_art"
            if sid in _STYLES:
                looks.add(sid)
    return looks


def _art_style_badges(records, looks_used=None):
    """Badges for the looks a user has rendered: per-look, group golds and style-group variety."""
    earned = set()
    if any(r.get("sprite_status") == "ok" or r.get("sprite_image") for r in records):
        earned.add("first_art")
    looks = _rendered_looks(records, looks_used)
    earned |= {f"style_{sid}" for sid in looks}
    groups = {_style_group(sid) for sid in looks}
    if len(groups) >= 3:
        earned.add("styles_3")
    if len(groups) >= 5:
        earned.add("styles_5")
    if len(groups) >= len(_ART_STYLE_IDS):
        earned.add("styles_all")
    return with_style_golds(earned)


def evaluate_badges(records, routes=None, quests_completed=0, events_created=0, checkins=0, rarities=None, secret_progress=None, hunts_completed=0, spotlight_hits=0, quest_streak_best=0, tz=None, looks_used=None, photo_meets=0, comments=0, comment_hearts=0):
    """records + routes (list of dicts) + quests_completed -> set of earned badge ids.
    tz = user's saved IANA timezone so time-based badges use local, not UTC, time."""
    routes = routes or []
    zone = _resolve_zone(tz)
    known = _known_records(records)
    known_real = _real_records(known)

    type_counts = _type_counts(known_real)
    distinct_types = set(type_counts.keys())
    make_counts = Counter(
        _norm(r.get("make")) for r in known_real if _norm(r.get("make")) not in ("", "unknown")
    )
    makes = set(make_counts.keys())

    route_earned, wcats = _route_badges(routes)

    earned = set()
    earned |= _scan_badges(len(known))
    earned |= _type_badges(type_counts)
    earned |= _subtype_badges(known)
    earned |= _toy_rarity_badges(rarities)
    earned |= _diversity_badges(known_real)
    earned |= _make_badges(make_counts, makes)
    earned |= _location_badges(known)
    earned |= _color_badges(known)
    earned |= _livery_badges(known)
    earned |= _trait_badges(known)
    earned |= _ownership_badges(known)
    earned |= _generation_badges(known)
    earned |= _time_badges(known, zone)
    earned |= _holiday_badges(known, zone)
    earned |= route_earned
    earned |= _quest_badges(quests_completed)
    earned |= _event_badges(events_created, checkins)
    earned |= _photo_badges(photo_meets)
    earned |= _comment_badges(comments, comment_hearts)
    earned |= _rarity_badges(rarities)
    earned |= _secret_badges(makes, distinct_types, wcats)
    earned |= _art_style_badges(records, looks_used)
    if (secret_progress or {}).get("garage_warmed"):
        earned.add("garage_whisperer")
    if int(hunts_completed or 0) >= 1:
        earned.add("holiday_hunter")
    if int(spotlight_hits or 0) >= 1:
        earned.add("spotlight_spotter")
    if int(quest_streak_best or 0) >= 7:
        earned.add("quest_streak_7")
    if int(quest_streak_best or 0) >= 30:
        earned.add("quest_streak_30")
    return earned



# Badge id -> (metric_key, target) for count-based badges, so the UI can show
# progress toward the next locked badge. Non-count badges have no progress bar.
_PROGRESS_SPECS = {
    "first_scan": ("scans", 1), "scans_5": ("scans", 5), "scans_10": ("scans", 10),
    "scans_25": ("scans", 25), "scans_50": ("scans", 50), "scans_75": ("scans", 75),
    "scans_100": ("scans", 100), "scans_150": ("scans", 150), "scans_200": ("scans", 200),
    "scans_250": ("scans", 250), "scans_500": ("scans", 500),
    "unique_5": ("models", 5), "unique_10": ("models", 10), "unique_25": ("models", 25), "unique_50": ("models", 50),
    "makes_5": ("makes", 5), "makes_10": ("makes", 10), "makes_25": ("makes", 25),
    "all_terrain": ("types", 4), "types_8": ("types", 8), "types_all": ("types", len(_TYPES)),
    "places_3": ("places", 3), "places_5": ("places", 5), "places_10": ("places", 10), "globetrotter": ("places", 20),
    "rainbow_5": ("colors", 5), "rainbow_10": ("colors", 10),
    "livery_1": ("liveries", 1), "livery_5": ("liveries", 5), "livery_10": ("liveries", 10),
    "livery_distinct_5": ("liveries_distinct", 5),
    "trait_variety_5": ("traits", 5), "trait_variety_10": ("traits", 10), "trait_variety_15": ("traits", 15),
    "styles_3": ("art_styles", 3), "styles_5": ("art_styles", 5), "styles_all": ("art_styles", len(_ART_STYLE_IDS)),
    "owner_1": ("owned", 1), "fleet_5": ("owned", 5), "fleet_10": ("owned", 10),
    "streak_3": ("streak", 3), "streak_7": ("streak", 7), "streak_30": ("streak", 30),
    "first_route": ("routes", 1), "routes_5": ("routes", 5), "routes_10": ("routes", 10), "routes_25": ("routes", 25),
    "dist_10": ("distance", 10), "dist_50": ("distance", 50), "dist_100": ("distance", 100),
    "dist_500": ("distance", 500), "dist_1000": ("distance", 1000),
    "quest_1": ("quests", 1), "quest_10": ("quests", 10), "quest_25": ("quests", 25),
    "quest_50": ("quests", 50), "quest_100": ("quests", 100),
    "quest_streak_7": ("quest_streak", 7), "quest_streak_30": ("quest_streak", 30),
    "host_1": ("events", 1), "host_5": ("events", 5), "host_10": ("events", 10),
    "checkin_1": ("checkins", 1), "checkin_5": ("checkins", 5), "checkin_15": ("checkins", 15),
    "photo_1": ("photo_meets", 1), "photo_5": ("photo_meets", 5), "photo_10": ("photo_meets", 10),
    "comment_1": ("comments", 1), "comment_25": ("comments", 25), "comment_hearts_100": ("comment_hearts", 100),
    "rarity_legendary_1": ("legendary", 1), "rarity_legendary_3": ("legendary", 3),
    "rarity_epic_5": ("epic_plus", 5), "rarity_mythic_3": ("mythic", 3),
}


def _badge_metrics(records, routes, quests_completed, events_created, checkins, rarities, quest_streak_best=0, photo_meets=0, comments=0, comment_hearts=0, tz=None, looks_used=None):
    known = _known_records(records)
    known_real = _real_records(known)
    located = [r for r in known if r.get("lat") is not None and r.get("lng") is not None]
    groups_rendered = [_style_group(sid) for sid in _rendered_looks(records, looks_used)]
    liveries = [
        _norm(r.get("livery")) for r in known
        if _norm(r.get("livery")) not in ("", "unknown", "n/a", "none", "null")
    ]
    all_traits = set()
    for r in known:
        all_traits.update([t for t in (r.get("traits") or []) if t])
    routes = routes or []
    return {
        "scans": len(known),
        "models": len({(_norm(r.get("make")), _norm(r.get("model"))) for r in known_real}),
        "makes": len({_norm(r.get("make")) for r in known_real if _norm(r.get("make")) not in ("", "unknown")}),
        "types": len({
            _norm(r.get("vehicle_type")) for r in known_real
            if _norm(r.get("vehicle_type")) not in ("", "none", "unknown", "n/a")
        }),
        "places": len({(round(r["lat"], 1), round(r["lng"], 1)) for r in located}),
        "colors": len({
            _norm(r.get("color")) for r in known
            if _norm(r.get("color")) not in ("", "unknown", "n/a", "none")
        }),
        "liveries": len(liveries),
        "liveries_distinct": len(set(liveries)),
        "traits": len(all_traits),
        "art_styles": len({_style_group(sid) for sid in _rendered_looks(known, looks_used)}),
        # Gold group badges: the group's looks ever rendered (same looks the golds are awarded from).
        **{f"group_{g['id']}": groups_rendered.count(g["id"]) for g in _STYLE_GROUPS if g["badge"]},
        "owned": sum(1 for r in known if r.get("owned")),
        "streak": _longest_streak(_local_collect_dates(records, _resolve_zone(tz))),
        "routes": len(routes),
        "distance": int(sum((r.get("distance_km") or 0) for r in routes)),
        "quests": int(quests_completed or 0),
        "quest_streak": int(quest_streak_best or 0),
        "events": int(events_created or 0),
        "checkins": int(checkins or 0),
        "photo_meets": int(photo_meets or 0),
        "comments": int(comments or 0),
        "comment_hearts": int(comment_hearts or 0),
        "legendary": _tier_count(_real_rarities(rarities), _LEGENDARY_PLUS),
        "epic_plus": _tier_count(_real_rarities(rarities), _EPIC_PLUS),
        "mythic": _tier_count(_real_rarities(rarities), _MYTHIC),
    }


# Gold group badges show the standard "N of M" bar: looks in the group rendered.
_PROGRESS_SPECS.update({f"style_{g['id']}": (f"group_{g['id']}", len(g["looks"])) for g in _STYLE_GROUPS if g["badge"]})


def badge_progress(records, routes, quests_completed, events_created, checkins, rarities, quest_streak_best=0, photo_meets=0, comments=0, comment_hearts=0, tz=None, looks_used=None):
    """Return {badge_id: {current, target}} for count-based badges."""
    m = _badge_metrics(records, routes, quests_completed, events_created, checkins, rarities, quest_streak_best, photo_meets, comments, comment_hearts, tz, looks_used)
    out = {}
    for bid, (metric, target) in _PROGRESS_SPECS.items():
        out[bid] = {"current": int(m.get(metric, 0)), "target": target}
    return out


# ---- Phase 27: landmark rewards. One table (id, name, description, icon, tier) so the owner can rename easily.
LANDMARK_BADGES = [
    # Category firsts (bronze): the first stamp in each of the 11 categories.
    ("lm_cat_race_tracks", "Pit Lane Pass", "Get your first stamp at a race track.", "Gauge", "bronze"),
    ("lm_cat_roads_passes", "Summit Seeker", "Get your first stamp on a famous road or pass.", "Mountain", "bronze"),
    ("lm_cat_car_culture", "Scene Regular", "Get your first stamp at a car-culture spot.", "CarFront", "bronze"),
    ("lm_cat_garages", "Workshop Wanderer", "Get your first stamp at a historic garage or factory.", "Wrench", "bronze"),
    ("lm_cat_transport_museums", "Museum Piece", "Get your first stamp at a transport museum.", "Building2", "bronze"),
    ("lm_cat_airports", "Departure Lounge", "Get your first stamp at an airport or airfield.", "Plane", "bronze"),
    ("lm_cat_marinas_harbours", "Harbour Master", "Get your first stamp at a marina or harbour.", "Anchor", "bronze"),
    ("lm_cat_heritage_rail", "Platform Ticket", "Get your first stamp at a heritage railway or station.", "TrainFront", "bronze"),
    ("lm_cat_space", "Launch Window", "Get your first stamp at a space centre or launch site.", "Rocket", "bronze"),
    ("lm_cat_cycling", "Chain Gang", "Get your first stamp at a velodrome or cycling landmark.", "Bike", "bronze"),
    ("lm_cat_offroad", "Mud Plugger", "Get your first stamp at an off-road or trail park.", "TreePine", "bronze"),
    # Stamp milestones.
    ("lm_stamps_1", "First Stamp", "Check in at your first landmark.", "Stamp", "bronze"),
    ("lm_stamps_10", "Stamp Collector", "Collect 10 landmark stamps.", "Stamp", "silver"),
    ("lm_stamps_25", "Well Travelled", "Collect 25 landmark stamps.", "Stamp", "gold"),
    ("lm_stamps_50", "Seasoned Voyager", "Collect 50 landmark stamps.", "Stamp", "platinum"),
    ("lm_stamps_100", "Passport Legend", "Collect 100 landmark stamps.", "Stamp", "diamond"),
    # Countries.
    ("lm_countries_3", "Border Hopper", "Collect stamps in 3 countries.", "Flag", "silver"),
    ("lm_countries_10", "World Wanderer", "Collect stamps in 10 countries.", "Globe", "gold"),
    ("lm_countries_25", "Continental Drifter", "Collect stamps in 25 countries.", "Globe", "diamond"),
    # Continents ("Globetrotter" is already the name of the 20-places badge).
    ("lm_continents_6", "Six Continents", "Collect stamps on all 6 inhabited continents.", "Compass", "platinum"),
    # Every category.
    ("lm_grand_tour", "Grand Tour", "Collect a stamp in all 11 landmark categories.", "Landmark", "gold"),
    # Collection golds.
    ("lm_col_f1", "Full Season", "Stamp every circuit on the 2026 Formula One calendar.", "Flag", "gold"),
    ("lm_col_route66", "Mother Road", "Stamp every Route 66 landmark.", "Route", "gold"),
    ("lm_col_space", "Orbital Explorer", "Stamp every major orbital launch site.", "Rocket", "gold"),
]
for _b in LANDMARK_BADGES:
    _add(*_b)
LANDMARK_BADGE_IDS = {b[0] for b in LANDMARK_BADGES}
_LM_CATEGORIES = ("race_tracks", "roads_passes", "car_culture", "garages", "transport_museums", "airports",
                  "marinas_harbours", "heritage_rail", "space", "cycling", "offroad")
_LM_CONTINENTS = {"Africa", "Asia", "Europe", "North America", "South America", "Oceania"}

# Collections: landmark ids verified in backend/data/landmarks/final_set.jsonl (members missing from the data are
# listed in the Phase 27 CHANGELOG entry, never invented).
COLLECTIONS = {
    "f1": [  # 2026 Formula One calendar, all 24 rounds in race order
        "lm_Q171288", "lm_Q171358", "lm_Q174170", "lm_Q171332", "lm_Q102141307", "lm_Q106544792", "lm_Q172860",
        "lm_Q171400", "lm_Q171404", "lm_Q171566", "lm_Q171402", "lm_Q172851", "lm_Q171356", "lm_Q173083", "lm_Q171417",
        "lm_Q126193406", "lm_Q17004958", "lm_Q171390", "lm_Q59626", "lm_Q173099", "lm_Q171387", "lm_Q113112116",
        "lm_Q547535", "lm_Q172869"],
    "route66": [  # Chicago → Santa Monica (Hackberry General Store has no verifiable Wikidata/Wikipedia match)
        "lm_Q5530651", "lm_Q3497324", "lm_Q7598278", "lm_Q7580175", "lm_Q7492113", "lm_Q4791049", "lm_Q4884895",
        "lm_Q7564541", "lm_Q592557", "lm_Q7371513", "lm_Q6817929", "lm_Q6936003", "lm_Q6359999", "lm_Q14689385",
        "lm_Q5334840", "lm_Q4930019", "lm_Q139265205", "lm_Q7354299", "lm_Q4785159", "lm_Q7229596", "lm_Q15194442",
        "lm_Q25006039", "lm_Q16894510", "lm_Q7862894", "lm_Q106620783", "lm_Q7717822", "lm_Q254602", "lm_Q6842960",
        "lm_Q1324543", "lm_Q75693853", "lm_Q106685914", "lm_Q7372483", "lm_Q595439"],
    "space": [  # major orbital launch sites (whole sites, not individual pads)
        "lm_Q48821", "lm_Q334465", "lm_Q461492", "lm_Q182348", "lm_Q283842", "lm_Q16950811", "lm_Q177477",
        "lm_Q15778", "lm_Q1166191", "lm_Q308987", "lm_Q692677", "lm_Q1194479", "lm_Q734306", "lm_Q1246624",
        "lm_Q640273", "lm_Q742683", "lm_Q1077124", "lm_Q495281", "lm_Q28180879", "lm_Q16047974", "lm_Q377158",
        "lm_Q590092"],
}


def landmark_metrics(stamps) -> dict:
    """stamps: the member's check-ins ({landmark_id, category, country, continent})."""
    stamps = stamps or []
    ids = {s.get("landmark_id") for s in stamps}
    return {
        "lm_stamps": len(ids),
        "lm_countries": len({s.get("country") for s in stamps if s.get("country")}),
        "lm_continents": len({s.get("continent") for s in stamps} & _LM_CONTINENTS),
        "lm_categories": len({s.get("category") for s in stamps} & set(_LM_CATEGORIES)),
        **{f"lm_cat_{c}": sum(1 for s in stamps if s.get("category") == c) for c in _LM_CATEGORIES},
        **{f"lm_col_{k}": len(ids & set(v)) for k, v in COLLECTIONS.items()},
    }


_LM_PROGRESS = {
    **{f"lm_cat_{c}": (f"lm_cat_{c}", 1) for c in _LM_CATEGORIES},
    **{f"lm_stamps_{n}": ("lm_stamps", n) for n in (1, 10, 25, 50, 100)},
    **{f"lm_countries_{n}": ("lm_countries", n) for n in (3, 10, 25)},
    "lm_continents_6": ("lm_continents", 6), "lm_grand_tour": ("lm_categories", len(_LM_CATEGORIES)),
    **{f"lm_col_{k}": (f"lm_col_{k}", len(v)) for k, v in COLLECTIONS.items()},
}


def _target(bid, metric, target, ids, hidden):
    """Collections drop hidden landmarks from the target unless the member already stamped them (Phase 28)."""
    if not bid.startswith("lm_col_") or not hidden:
        return target
    col = set(COLLECTIONS[bid[len("lm_col_"):]])
    return len(col - (set(hidden) - ids))


def landmark_badges(stamps, hidden=()) -> set:
    m = landmark_metrics(stamps)
    ids = {s.get("landmark_id") for s in stamps or []}
    out = set()
    for bid, (metric, target) in _LM_PROGRESS.items():
        t = _target(bid, metric, target, ids, hidden)
        if t > 0 and m[metric] >= t:
            out.add(bid)
    return out


def landmark_progress(stamps, hidden=()) -> dict:
    m = landmark_metrics(stamps)
    ids = {s.get("landmark_id") for s in stamps or []}
    out = {}
    for bid, (metric, target) in _LM_PROGRESS.items():
        t = _target(bid, metric, target, ids, hidden)
        out[bid] = {"current": min(int(m[metric]), t), "target": t}
    return out
