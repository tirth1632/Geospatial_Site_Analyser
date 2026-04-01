from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class Settings:
    def __init__(self) -> None:
        self.frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
        self.osm_user_agent = os.getenv("OSM_USER_AGENT", "geospatial-site-readiness-analyzer/1.0")


@lru_cache
def get_settings() -> Settings:
    return Settings()
