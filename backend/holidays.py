"""Canonical registry of holiday seasons — the single source of truth for
holiday themes, badges, activation windows, and app-background effects.

Each holiday has an activation window. Fixed holidays use (m1, d1, m2, d2)
month/day ranges (windows may wrap across the new year). Variable / lunar
holidays use a per-year table that must be extended over time (see TODO).

While a window is active the app auto-applies that holiday's theme for all
users (unless they've opted out), awards its badge for any scan in the window,
and turns on its background effect. Themes are NEVER permanent — off-window
they don't exist. The Founder/admin can preview any theme year-round.

REMINDER: the variable-holiday tables below currently run through 2030. A
runtime check logs a warning once we reach the year before coverage ends
(i.e. from 2029) so this file gets refreshed in time. Extend `_VARIABLE`
(and bump the years) when you see that warning.
"""
import logging

logger = logging.getLogger(__name__)

from datetime import datetime, timezone

# ---- Windows -----------------------------------------------------------------
# Fixed windows: (start_month, start_day, end_month, end_day), inclusive.
# Variable windows: {year: (sm, sd, em, ed)} — approximate, ±a day or two.
# TODO: extend the variable tables each year (lunar / Islamic / Easter-based).

_VARIABLE = {
    "lunar":     {2026: (2, 14, 2, 20), 2027: (2, 3, 2, 9),    2028: (1, 23, 1, 29), 2029: (2, 10, 2, 16), 2030: (1, 31, 2, 6)},
    "diwali":    {2026: (11, 6, 11, 10), 2027: (10, 27, 10, 31), 2028: (10, 15, 10, 19), 2029: (11, 3, 11, 7), 2030: (10, 24, 10, 28)},
    "eid":       {2026: (3, 19, 3, 22), 2027: (3, 9, 3, 12),   2028: (2, 25, 2, 28), 2029: (2, 14, 2, 17), 2030: (2, 4, 2, 7)},
    "carnival":  {2026: (2, 14, 2, 17), 2027: (2, 6, 2, 9),    2028: (2, 26, 2, 29), 2029: (2, 10, 2, 13), 2030: (3, 2, 3, 5)},
    "holi":      {2026: (3, 3, 3, 4),   2027: (3, 21, 3, 22),  2028: (3, 10, 3, 11), 2029: (2, 28, 3, 1),  2030: (3, 19, 3, 20)},
    "midautumn": {2026: (9, 23, 9, 27), 2027: (9, 13, 9, 17),  2028: (10, 1, 10, 5), 2029: (9, 21, 9, 25), 2030: (9, 10, 9, 14)},
}

_FIXED = {
    "muertos":     (11, 1, 11, 2),
    "christmas":   (12, 20, 12, 26),
    "hanami":      (3, 25, 4, 10),
    "oktoberfest": (9, 20, 10, 6),
    "kwanzaa":     (12, 26, 1, 1),
    "halloween":   (10, 25, 11, 1),
    "midsummer":   (6, 19, 6, 25),
    "nye":         (12, 31, 1, 1),
    "stpatricks":  (3, 15, 3, 17),
    "aprilfools":  (4, 1, 4, 1),
}

# Priority order — the first active holiday in this list wins for theme
# auto-apply when windows overlap (badges are awarded for every match).
HOLIDAYS = [
    {"id": "nye",         "label": "New Year's Eve",       "effect": "confetti", "region": "Global"},
    {"id": "christmas",   "label": "Christmas",            "effect": "snow",     "region": "Global"},
    {"id": "kwanzaa",     "label": "Kwanzaa",              "effect": "embers",   "region": "Pan-African"},
    {"id": "lunar",       "label": "Lunar New Year",       "effect": "confetti", "region": "East Asia"},
    {"id": "carnival",    "label": "Rio Carnival",         "effect": "confetti", "region": "Brazil"},
    {"id": "eid",         "label": "Eid al-Fitr",          "effect": "stars",    "region": "Muslim world"},
    {"id": "holi",        "label": "Holi",                 "effect": "confetti", "region": "India"},
    {"id": "stpatricks",  "label": "St. Patrick's Day",    "effect": "clovers",  "region": "Ireland"},
    {"id": "hanami",      "label": "Cherry Blossom",       "effect": "petals",   "region": "Japan"},
    {"id": "aprilfools",  "label": "April Fools' Day",     "effect": "confetti", "region": "Global"},
    {"id": "diwali",      "label": "Diwali",               "effect": "embers",   "region": "India"},
    {"id": "muertos",     "label": "Día de los Muertos",   "effect": "petals",   "region": "Mexico"},
    {"id": "midautumn",   "label": "Mid-Autumn Festival",  "effect": "lanterns", "region": "China"},
    {"id": "oktoberfest", "label": "Oktoberfest",          "effect": "none",     "region": "Germany"},
    {"id": "midsummer",   "label": "Midsummer",            "effect": "petals",   "region": "Scandinavia"},
    {"id": "halloween",   "label": "Halloween",            "effect": "bats",     "region": "Global"},
]

HOLIDAY_IDS = [h["id"] for h in HOLIDAYS]
HOLIDAY_MAP = {h["id"]: h for h in HOLIDAYS}

# Seasonal-leaderboard metric per holiday: "hauls" (vehicles collected in window)
# or "miles" (route distance in window). Defaults to "hauls".
SEASONAL_METRIC = {
    "nye": "miles", "midsummer": "miles", "oktoberfest": "miles",
}


def _window_for(hid: str, year: int):
    if hid in _FIXED:
        return _FIXED[hid]
    return _VARIABLE.get(hid, {}).get(year)


def _in_window(dt: datetime, win) -> bool:
    """Inclusive month/day membership test; supports year-wrapping windows."""
    if not win:
        return False
    sm, sd, em, ed = win
    md = (dt.month, dt.day)
    start, end = (sm, sd), (em, ed)
    if start <= end:
        return start <= md <= end
    # wraps across the new year (e.g. Dec 31 -> Jan 1)
    return md >= start or md <= end


def holiday_active(hid: str, dt: datetime | None = None) -> bool:
    dt = dt or datetime.now(timezone.utc)
    # a wrapping window that starts in December must also be checked against the
    # previous year's table entry when we're in January.
    if _in_window(dt, _window_for(hid, dt.year)):
        return True
    win_prev = _window_for(hid, dt.year - 1)
    if win_prev:
        sm, sd, em, ed = win_prev
        if (sm, sd) > (em, ed) and (dt.month, dt.day) <= (em, ed):
            return True
    return False


def active_holiday(dt: datetime | None = None):
    """Return the highest-priority active holiday dict, or None.
    PG_HOLIDAY_OVERRIDE=<id> forces a holiday (for founder testing / promos)."""
    import os
    override = os.environ.get("PG_HOLIDAY_OVERRIDE", "").strip()
    if override:
        return HOLIDAY_MAP.get(override)
    dt = dt or datetime.now(timezone.utc)
    for h in HOLIDAYS:
        if holiday_active(h["id"], dt):
            return h
    return None


def active_badge_ids(dt: datetime) -> set:
    """Holiday badge ids whose window contains `dt` (for badge evaluation)."""
    return {f"hol_{h['id']}" for h in HOLIDAYS if holiday_active(h["id"], dt)}


def _window_dt(win, ref_year: int):
    """Concrete UTC (start, end) datetimes for a (sm,sd,em,ed) window in a year;
    end is inclusive to end-of-day, and wraps into the next year when needed."""
    sm, sd, em, ed = win
    start = datetime(ref_year, sm, sd, 0, 0, 0, tzinfo=timezone.utc)
    end_year = ref_year + 1 if (sm, sd) > (em, ed) else ref_year
    end = datetime(end_year, em, ed, 23, 59, 59, tzinfo=timezone.utc)
    return start, end


def active_window_range(dt: datetime | None = None):
    """The concrete date range of the currently-active holiday window, or None.
    Returns {id, label, start, end}. Honors PG_HOLIDAY_OVERRIDE (falls back to
    the current year's window for the forced holiday when off-season)."""
    dt = dt or datetime.now(timezone.utc)
    h = active_holiday(dt)
    if not h:
        return None
    hid = h["id"]
    # Prefer the window instance that actually contains `dt` (this year or prev
    # year for wrapping windows like NYE/Kwanzaa).
    for yr in (dt.year, dt.year - 1):
        win = _window_for(hid, yr)
        if win:
            s, e = _window_dt(win, yr)
            if s <= dt <= e:
                return {"id": hid, "label": h["label"], "start": s, "end": e}
    # Forced via override while off-season: use this year's window if defined.
    win = _window_for(hid, dt.year)
    if win:
        s, e = _window_dt(win, dt.year)
        return {"id": hid, "label": h["label"], "start": s, "end": e}
    return None


_MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def holiday_calendar(year: int | None = None, dt: datetime | None = None) -> list[dict]:
    """Chronological calendar of holiday windows for a given year. Variable
    holidays are resolved from the per-year tables, so the calendar refreshes
    automatically each year (and marks entries as 'unknown' once the tables run
    out — a cue to extend `_VARIABLE`). `priority` is the theme-overlap winner
    order (lower wins); `active` reflects whether it's live right now."""
    dt = dt or datetime.now(timezone.utc)
    year = year or dt.year
    rows = []
    for idx, h in enumerate(HOLIDAYS):
        hid = h["id"]
        variable = hid in _VARIABLE
        win = _window_for(hid, year)
        entry = {
            "id": hid,
            "label": h["label"],
            "region": h["region"],
            "effect": h["effect"],
            "type": "variable" if variable else "fixed",
            "priority": idx + 1,
            "active": holiday_active(hid, dt) if year == dt.year else False,
        }
        if win:
            sm, sd, em, ed = win
            wraps = (sm, sd) > (em, ed)
            end_year = year + 1 if wraps else year
            entry.update({
                "start": f"{year:04d}-{sm:02d}-{sd:02d}",
                "end": f"{end_year:04d}-{em:02d}-{ed:02d}",
                "start_label": f"{_MONTHS[sm]} {sd}",
                "end_label": f"{_MONTHS[em]} {ed}",
                "known": True,
                "_sort": (sm, sd),
            })
        else:
            entry.update({
                "start": None, "end": None,
                "start_label": "TBD", "end_label": "TBD",
                "known": False,
                "_sort": (13, 0),  # push unknown dates to the end
            })
        rows.append(entry)
    rows.sort(key=lambda r: r["_sort"])
    for r in rows:
        r.pop("_sort", None)
    return rows



# ---- Reminder: warn when the variable-holiday tables are about to run out ----
# The last year every variable holiday still has a window for.
COVERAGE_UNTIL = min(max(years) for years in _VARIABLE.values())


def table_needs_refresh(dt: datetime | None = None) -> bool:
    """True once we're within a year of the tables running out (from 2029)."""
    dt = dt or datetime.now(timezone.utc)
    return dt.year >= COVERAGE_UNTIL - 1


def coverage_status(dt: datetime | None = None) -> dict:
    dt = dt or datetime.now(timezone.utc)
    return {
        "coverage_until": COVERAGE_UNTIL,
        "needs_refresh": table_needs_refresh(dt),
        "current_year": dt.year,
    }


# Emitted at import (server startup). Starting in 2029 this nags on every boot
# until someone extends `_VARIABLE` past 2030.
if table_needs_refresh():
    logger.warning(
        "HOLIDAY DATE TABLES NEED REFRESH: variable-holiday windows only cover "
        "through %s. Extend `_VARIABLE` in backend/holidays.py with the next "
        "years' dates (Lunar NY, Diwali, Eid, Holi, Mid-Autumn, Carnival).",
        COVERAGE_UNTIL,
    )
