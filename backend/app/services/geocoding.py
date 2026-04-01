from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException


class GeocodingService:
    def __init__(self, user_agent: str) -> None:
        self._client = httpx.AsyncClient(
            timeout=20.0,
            headers={"User-Agent": user_agent},
        )
        self._nominatim_url = "https://nominatim.openstreetmap.org/search"

    async def close(self) -> None:
        await self._client.aclose()

    async def geocode_india(self, location_query: str) -> dict[str, Any]:
        response = await self._client.get(
            self._nominatim_url,
            params={
                "q": location_query,
                "countrycodes": "in",
                "format": "jsonv2",
                "limit": 1,
                "addressdetails": 1,
            },
        )
        if response.status_code != 200:
            raise HTTPException(status_code=502, detail="Nominatim geocoding request failed.")

        payload = response.json()
        if not payload:
            raise HTTPException(status_code=404, detail=f"No location found for '{location_query}'.")

        best = payload[0]
        return {
            "formatted_address": best.get("display_name", location_query),
            "lat": float(best["lat"]),
            "lng": float(best["lon"]),
        }
