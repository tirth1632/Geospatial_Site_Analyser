from typing import Any

from pydantic import BaseModel, Field, field_validator


class AnalyzeLocationRequest(BaseModel):
    location: str = Field(..., min_length=2, max_length=255)
    business_type: str = Field(..., min_length=2, max_length=50)

    @field_validator("location")
    @classmethod
    def normalize_location(cls, value: str) -> str:
        return value.strip()

    @field_validator("business_type")
    @classmethod
    def normalize_business_type(cls, value: str) -> str:
        return value.strip().lower().replace(" ", "_")


class LocationPoint(BaseModel):
    lat: float
    lng: float


class OSMPlace(BaseModel):
    id: str
    name: str
    category: str
    location: LocationPoint
    distance_meters: float
    tags: dict[str, Any] = Field(default_factory=dict)


class ScoreItem(BaseModel):
    label: str
    score: float
    max_score: float
    reasoning: str


class AnalyzeLocationResponse(BaseModel):
    total_score: float
    breakdown: dict[str, float]
    score_details: list[ScoreItem]
    explanation: str
    coordinates: LocationPoint
    formatted_address: str
    raw_data: dict[str, Any]
