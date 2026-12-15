import datetime as dt
from zoneinfo import ZoneInfo
from conftest import make_full_vehicle, mdb

def local_at(tz, days_ago, hh=12, mm=0):
    z = ZoneInfo(tz); today = dt.datetime.now(z).date() - dt.timedelta(days=days_ago)
    return dt.datetime(today.year, today.month, today.day, hh, mm, tzinfo=z).astimezone(dt.timezone.utc).isoformat()

def plant(c, slug, tz, days, **kw):
    return [make_full_vehicle(slug, c.user_id, collected=True, created_at=local_at(tz, d), **kw) for d in days]

def set_tz(c, tz, **extra):
    mdb.users.update_one({"user_id": c.user_id}, {"$set": {"timezone": tz, **extra}})

def evening_tz():
    """A fixed-offset zone where local time is currently 19:xx-20:xx (so the >=18h nudge fires)."""
    h = dt.datetime.now(dt.timezone.utc).hour
    off = (19 - h + 12) % 24 - 12  # local = utc + off
    return f"Etc/GMT{'-' if off >= 0 else '+'}{abs(off)}"
