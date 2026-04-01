from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Any

import httpx
from fastapi import HTTPException

from app.models.schemas import OSMPlace


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_m = 6371000
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    lat1_r = radians(lat1)
    lat2_r = radians(lat2)
    a = sin(d_lat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(d_lon / 2) ** 2
    return 2 * radius_m * asin(sqrt(a))


class OverpassService:
    def __init__(self, user_agent: str) -> None:
        self._client = httpx.AsyncClient(
            timeout=35.0,
            headers={"User-Agent": user_agent},
        )
        self._overpass_urls = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
        ]

    async def close(self) -> None:
        await self._client.aclose()

    async def _query(self, overpass_query: str) -> list[dict[str, Any]]:
        last_error = "Overpass query failed."
        for url in self._overpass_urls:
            # Retry per endpoint because Overpass public instances can be busy.
            for _ in range(2):
                try:
                    response = await self._client.post(
                        url,
                        content=overpass_query,
                        headers={"Content-Type": "text/plain"},
                    )
                except httpx.HTTPError:
                    last_error = f"Overpass request error on {url}."
                    continue

                if response.status_code == 200:
                    payload = response.json()
                    return payload.get("elements", [])

                if response.status_code in {429, 502, 503, 504}:
                    last_error = f"Overpass server busy ({response.status_code}) on {url}."
                    continue

                snippet = response.text.strip()[:140] if response.text else ""
                last_error = f"Overpass query failed ({response.status_code}) on {url}. {snippet}".strip()
                break

        raise HTTPException(status_code=502, detail=last_error)

    def _to_place(self, element: dict[str, Any], center_lat: float, center_lng: float) -> OSMPlace | None:
        tags = element.get("tags", {})
        if "lat" in element and "lon" in element:
            lat = float(element["lat"])
            lng = float(element["lon"])
        elif "center" in element:
            lat = float(element["center"]["lat"])
            lng = float(element["center"]["lon"])
        else:
            return None

        place_name = tags.get("name") or tags.get("brand") or "Unnamed place"
        category = tags.get("amenity") or tags.get("shop") or tags.get("office") or tags.get("highway") or "unknown"
        distance_meters = haversine_meters(center_lat, center_lng, lat, lng)
        return OSMPlace(
            id=f"{element.get('type', 'item')}-{element.get('id', 'unknown')}",
            name=place_name,
            category=category,
            location={"lat": lat, "lng": lng},
            distance_meters=round(distance_meters, 1),
            tags=tags,
        )

    async def get_competitors(self, lat: float, lng: float, radius_m: int, business_type: str) -> list[OSMPlace]:
        competitor_tag = self._map_business_to_tag(business_type)
        query = f"""
[out:json][timeout:60];
(
  node[{competitor_tag}](around:{radius_m},{lat},{lng});
  way[{competitor_tag}](around:{radius_m},{lat},{lng});
  relation[{competitor_tag}](around:{radius_m},{lat},{lng});
);
out center;
"""
        elements = await self._query(query)
        places: list[OSMPlace] = []
        for element in elements:
            place = self._to_place(element, lat, lng)
            if place:
                places.append(place)
        places.sort(key=lambda item: item.distance_meters)
        return places

    async def get_pois(self, lat: float, lng: float, radius_m: int) -> list[OSMPlace]:
        query = f"""
[out:json][timeout:60];
(
  node[shop](around:{radius_m},{lat},{lng});
  way[shop](around:{radius_m},{lat},{lng});
  relation[shop](around:{radius_m},{lat},{lng});
  node[office](around:{radius_m},{lat},{lng});
  way[office](around:{radius_m},{lat},{lng});
  relation[office](around:{radius_m},{lat},{lng});
  node[amenity~"restaurant|cafe|bank|hospital|school|college|university|cinema|bus_station|marketplace|pharmacy"](around:{radius_m},{lat},{lng});
  way[amenity~"restaurant|cafe|bank|hospital|school|college|university|cinema|bus_station|marketplace|pharmacy"](around:{radius_m},{lat},{lng});
  relation[amenity~"restaurant|cafe|bank|hospital|school|college|university|cinema|bus_station|marketplace|pharmacy"](around:{radius_m},{lat},{lng});
);
out center;
"""
        elements = await self._query(query)
        places: list[OSMPlace] = []
        for element in elements:
            place = self._to_place(element, lat, lng)
            if place:
                places.append(place)
        places.sort(key=lambda item: item.distance_meters)
        return places

    async def get_road_density(self, lat: float, lng: float, radius_m: int) -> dict[str, float]:
        query = f"""
[out:json][timeout:60];
(
  way[highway](around:{radius_m},{lat},{lng});
);
out center;
"""
        elements = await self._query(query)
        road_count = len(elements)
        area_sq_km = 3.14159 * ((radius_m / 1000) ** 2)
        roads_per_sq_km = road_count / area_sq_km if area_sq_km > 0 else 0.0
        return {
            "road_count": float(road_count),
            "roads_per_sq_km": round(roads_per_sq_km, 2),
        }

    def _map_business_to_tag(self, business_type: str) -> str:
        mapping = {
            "restaurant": '["amenity"="restaurant"]',
            "cafe": '["amenity"="cafe"]',
            "pharmacy": '["amenity"="pharmacy"]',
            "warehouse": '["building"="warehouse"]',
            "supermarket": '["shop"="supermarket"]',
            "bank": '["amenity"="bank"]',
        }
        return mapping.get(business_type, f'["shop"="{business_type}"]')
