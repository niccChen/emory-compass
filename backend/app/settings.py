from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    compass_catalog_path: str = "backend/data/seed_catalog.json"
    frontend_origin: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def catalog_path(self) -> Path:
        configured = Path(self.compass_catalog_path)
        if configured.is_absolute():
            return configured
        project_root = Path(__file__).resolve().parents[2]
        return project_root / configured


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

