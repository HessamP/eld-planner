"""
Routing service using Nominatim (free) + OSRM (free).
"""
import requests
import math
from typing import Tuple, Optional

NOMINATIM_BASE = "https://nominatim.openstreetmap.org"
OSRM_BASE = "https://router.project-osrm.org/route/v1/driving"


def geocode_location(location: str) -> Optional[Tuple[float, float]]:
    try:
        resp = requests.get(
            f"{NOMINATIM_BASE}/search",
            params={"q": location, "format": "json", "limit": 1},
            headers={"User-Agent": "ELD-TripPlanner/1.0"},
            timeout=8,
        )
        data = resp.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        print(f"Geocode error '{location}': {e}")
    return None


def haversine_miles(lat1, lon1, lat2, lon2) -> float:
    R = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def get_route(
    origin: Tuple[float, float],
    pickup: Tuple[float, float],
    dropoff: Tuple[float, float],
) -> dict:
    try:
        coords = f"{origin[1]},{origin[0]};{pickup[1]},{pickup[0]};{dropoff[1]},{dropoff[0]}"
        resp = requests.get(
            f"{OSRM_BASE}/{coords}",
            params={"overview": "full", "geometries": "geojson"},
            timeout=10,
        )
        data = resp.json()
        if data.get("code") == "Ok" and data.get("routes"):
            route = data["routes"][0]
            legs = route["legs"]
            d1 = legs[0]["distance"] / 1609.344
            d2 = legs[1]["distance"] / 1609.344
            return {
                "success": True,
                "dist_to_pickup_miles": round(d1, 1),
                "dist_pickup_to_dropoff_miles": round(d2, 1),
                "total_miles": round(d1 + d2, 1),
                "geometry": route["geometry"],
                "source": "osrm",
            }
    except Exception as e:
        print(f"OSRM error: {e}")

    # Fallback: haversine * 1.3 road factor
    d1 = haversine_miles(*origin, *pickup) * 1.3
    d2 = haversine_miles(*pickup, *dropoff) * 1.3
    return {
        "success": True,
        "dist_to_pickup_miles": round(d1, 1),
        "dist_pickup_to_dropoff_miles": round(d2, 1),
        "total_miles": round(d1 + d2, 1),
        "geometry": {
            "type": "LineString",
            "coordinates": [
                [origin[1], origin[0]],
                [pickup[1], pickup[0]],
                [dropoff[1], dropoff[0]],
            ],
        },
        "source": "haversine_fallback",
    }
