from __future__ import annotations

from app.models.schemas import OSMPlace, ScoreItem


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _round_score(value: float) -> float:
    return round(value, 1)


def score_competitor_density(competitors: list[OSMPlace]) -> ScoreItem:
    competitor_count = len(competitors)
    if competitor_count <= 2:
        score = 18 + competitor_count * 2
        reasoning = "Low competition gives easier entry but may indicate weaker proven demand."
    elif competitor_count <= 10:
        score = 30 - abs(competitor_count - 6) * 1.8
        reasoning = "Moderate competition indicates an active market with manageable saturation."
    elif competitor_count <= 20:
        score = 16 - (competitor_count - 10) * 1.1
        reasoning = "High competition increases customer acquisition pressure."
    else:
        score = 5
        reasoning = "Very high competitor saturation reduces market entry attractiveness."
    return ScoreItem(
        label="Competitor density",
        score=_round_score(_clamp(score, 0, 30)),
        max_score=30,
        reasoning=f"{reasoning} Competitors found in radius: {competitor_count}.",
    )


def score_accessibility(roads_per_sq_km: float) -> ScoreItem:
    if roads_per_sq_km >= 60:
        score = 30
    elif roads_per_sq_km >= 40:
        score = 24 + (roads_per_sq_km - 40) * 0.3
    elif roads_per_sq_km >= 20:
        score = 14 + (roads_per_sq_km - 20) * 0.5
    elif roads_per_sq_km >= 8:
        score = 6 + (roads_per_sq_km - 8) * 0.67
    else:
        score = roads_per_sq_km * 0.75

    reasoning = (
        f"Road density is {roads_per_sq_km:.2f} highways per sq km in the analysis radius. "
        "Higher connected road density typically improves accessibility."
    )
    return ScoreItem(
        label="Accessibility",
        score=_round_score(_clamp(score, 0, 30)),
        max_score=30,
        reasoning=reasoning,
    )


def score_poi_attractiveness(pois: list[OSMPlace]) -> ScoreItem:
    poi_count = len(pois)
    unique_categories = len({poi.category for poi in pois})

    volume_component = min(poi_count * 0.45, 14.0)
    variety_component = min(unique_categories * 0.9, 6.0)
    score = _clamp(volume_component + variety_component, 0, 20)

    reasoning = (
        f"Nearby supporting POIs: {poi_count} across {unique_categories} categories. "
        "Higher POI volume and diversity improve footfall potential."
    )
    return ScoreItem(label="POI attractiveness", score=_round_score(score), max_score=20, reasoning=reasoning)


def score_demand_proxy(competitors: list[OSMPlace], pois: list[OSMPlace], roads_per_sq_km: float) -> ScoreItem:
    competitor_count = len(competitors)
    poi_count = len(pois)
    activity_density = competitor_count + poi_count

    activity_component = min(activity_density * 0.35, 12.0)
    road_component = min(roads_per_sq_km * 0.18, 4.0)
    balance_component = 4.0 if 3 <= competitor_count <= 12 else 2.0
    score = _clamp(activity_component + road_component + balance_component, 0, 20)

    reasoning = (
        f"Demand proxy uses observable local activity: {competitor_count} competitors, {poi_count} POIs, "
        f"and road density {roads_per_sq_km:.2f}. Balanced competition plus strong activity improves the score."
    )
    return ScoreItem(label="Demand proxy", score=_round_score(score), max_score=20, reasoning=reasoning)


def build_summary(score_items: list[ScoreItem]) -> str:
    total = sum(item.score for item in score_items)
    strongest = max(score_items, key=lambda item: item.score / item.max_score if item.max_score else 0)
    weakest = min(score_items, key=lambda item: item.score / item.max_score if item.max_score else 0)
    return (
        f"Site readiness score is {total:.1f}/100. Strongest factor: {strongest.label} ({strongest.score:.1f}/{strongest.max_score:.0f}). "
        f"Main constraint: {weakest.label} ({weakest.score:.1f}/{weakest.max_score:.0f})."
    )
