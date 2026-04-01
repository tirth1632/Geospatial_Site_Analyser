from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.analysis import router as analysis_router
from app.core.config import get_settings


settings = get_settings()

app = FastAPI(
    title="GeoSpatial Site Readiness Analyzer",
    version="1.0.0",
    description="Analyzes Indian sites using OpenStreetMap data (Nominatim + Overpass) and an explainable readiness score.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(analysis_router)
