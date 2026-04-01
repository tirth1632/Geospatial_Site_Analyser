from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.models.schemas import AnalyzeLocationRequest, AnalyzeLocationResponse
from app.services.geocoding import GeocodingService
from app.services.overpass import OverpassService
from app.services.scoring import (
    build_summary,
    score_accessibility,
    score_competitor_density,
    score_demand_proxy,
    score_poi_attractiveness,
)


router = APIRouter(tags=["analysis"])


async def get_geocoding_service(settings: Settings = Depends(get_settings)) -> AsyncGenerator[GeocodingService]:
    service = GeocodingService(settings.osm_user_agent)
    try:
        yield service
    finally:
        await service.close()


async def get_overpass_service(settings: Settings = Depends(get_settings)) -> AsyncGenerator[OverpassService]:
    service = OverpassService(settings.osm_user_agent)
    try:
        yield service
    finally:
        await service.close()


@router.post("/analyze-location", response_model=AnalyzeLocationResponse)
async def analyze_location(
    payload: AnalyzeLocationRequest,
    geocoding: GeocodingService = Depends(get_geocoding_service),
    overpass: OverpassService = Depends(get_overpass_service),
) -> AnalyzeLocationResponse:
    geocoded = await geocoding.geocode_india(payload.location)
    lat = geocoded["lat"]
    lng = geocoded["lng"]

    warnings: list[str] = []
    competitors = []
    pois = []
    roads = {"road_count": 0.0, "roads_per_sq_km": 0.0}

    try:
        competitors = await overpass.get_competitors(lat, lng, radius_m=1500, business_type=payload.business_type)
    except HTTPException as exc:
        warnings.append(f"Competitor data unavailable: {exc.detail}")

    try:
        pois = await overpass.get_pois(lat, lng, radius_m=2000)
    except HTTPException as exc:
        warnings.append(f"POI data unavailable: {exc.detail}")

    try:
        roads = await overpass.get_road_density(lat, lng, radius_m=2000)
    except HTTPException as exc:
        warnings.append(f"Road network data unavailable: {exc.detail}")

    roads_per_sq_km = float(roads.get("roads_per_sq_km", 0.0))

    competitor_item = score_competitor_density(competitors)
    accessibility_item = score_accessibility(roads_per_sq_km)
    poi_item = score_poi_attractiveness(pois)
    demand_item = score_demand_proxy(competitors, pois, roads_per_sq_km)

    score_items = [competitor_item, accessibility_item, poi_item, demand_item]
    total_score = round(sum(item.score for item in score_items), 1)

    base_explanation = build_summary(score_items)
    if warnings:
        base_explanation = (
            f"{base_explanation} Partial OSM data was unavailable for this request, "
            "so some factors were conservatively scored."
        )

    return AnalyzeLocationResponse(
        total_score=total_score,
        breakdown={
            "competitor": competitor_item.score,
            "accessibility": accessibility_item.score,
            "poi": poi_item.score,
            "demand": demand_item.score,
        },
        score_details=score_items,
        explanation=base_explanation,
        coordinates={"lat": lat, "lng": lng},
        formatted_address=geocoded["formatted_address"],
        raw_data={
            "competitors": [item.model_dump() for item in competitors[:100]],
            "pois": [item.model_dump() for item in pois[:150]],
            "road_network": roads,
            "warnings": warnings,
        },
    )
