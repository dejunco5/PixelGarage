import math
import logging

import httpx

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather code -> (label, lucide icon name used on the frontend)
_WMO = {
    0: ("Clear sky", "Sun"),
    1: ("Mainly clear", "Sun"),
    2: ("Partly cloudy", "CloudSun"),
    3: ("Overcast", "Cloud"),
    45: ("Fog", "CloudFog"),
    48: ("Rime fog", "CloudFog"),
    51: ("Light drizzle", "CloudDrizzle"),
    53: ("Drizzle", "CloudDrizzle"),
    55: ("Dense drizzle", "CloudDrizzle"),
    56: ("Freezing drizzle", "CloudDrizzle"),
    57: ("Freezing drizzle", "CloudDrizzle"),
    61: ("Light rain", "CloudRain"),
    63: ("Rain", "CloudRain"),
    65: ("Heavy rain", "CloudRainWind"),
    66: ("Freezing rain", "CloudRain"),
    67: ("Freezing rain", "CloudRainWind"),
    71: ("Light snow", "CloudSnow"),
    73: ("Snow", "CloudSnow"),
    75: ("Heavy snow", "CloudSnow"),
    77: ("Snow grains", "CloudSnow"),
    80: ("Rain showers", "CloudRain"),
    81: ("Rain showers", "CloudRain"),
    82: ("Violent showers", "CloudRainWind"),
    85: ("Snow showers", "CloudSnow"),
    86: ("Snow showers", "CloudSnow"),
    95: ("Thunderstorm", "CloudLightning"),
    96: ("Thunderstorm + hail", "CloudLightning"),
    99: ("Thunderstorm + hail", "CloudLightning"),
}


def haversine_km(a: tuple, b: tuple) -> float:
    """Great-circle distance between two (lat, lng) points in kilometers."""
    r = 6371.0
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


def path_distance_km(points) -> float:
    total = 0.0
    for i in range(1, len(points)):
        total += haversine_km(
            (points[i - 1]["lat"], points[i - 1]["lng"]),
            (points[i]["lat"], points[i]["lng"]),
        )
    return round(total, 2)


async def fetch_weather(lat: float, lng: float):
    """Current weather at a coordinate via Open-Meteo (free, no key). Best-effort."""
    try:
        async with httpx.AsyncClient() as c:
            r = await c.get(
                OPEN_METEO_URL,
                params={
                    "latitude": lat,
                    "longitude": lng,
                    "current": "temperature_2m,weather_code",
                },
                timeout=10,
            )
        if r.status_code != 200:
            return None
        cur = r.json().get("current") or {}
        code = int(cur.get("weather_code", -1))
        label, icon = _WMO.get(code, ("Unknown", "Cloud"))
        return {
            "temp_c": cur.get("temperature_2m"),
            "code": code,
            "label": label,
            "icon": icon,
        }
    except Exception as e:
        logger.error(f"Weather fetch failed: {e}")
        return None
