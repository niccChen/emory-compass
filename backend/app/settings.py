# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    # Supabase Postgres is the default catalog; set COMPASS_CATALOG_SOURCE=json to use the bundled file offline.
    compass_catalog_source: Literal["json", "postgres"] = "postgres"
    compass_catalog_path: str = "backend/data/seed_catalog.json"
    supabase_db_url: str = ""
    compass_embedding_model: str = "sentence-transformers/all-mpnet-base-v2"
    compass_index_dir: str = "backend/data/index"
    compass_reranker_path: str = "backend/data/models/linear_reranker.joblib"
    compass_training_path: str = "backend/data/reranker_training.json"
    compass_llm_mode: Literal["auto", "off", "required"] = "auto"
    compass_llm_timeout: float = Field(default=30.0, gt=0, allow_inf_nan=False)
    compass_llm_request_timeout: float = Field(default=45.0, gt=0, allow_inf_nan=False)
    frontend_origin: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def catalog_path(self) -> Path:
        configured = Path(self.compass_catalog_path)
        if configured.is_absolute():
            return configured
        return self.resolve_path(configured)

    def resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        return path if path.is_absolute() else Path(__file__).resolve().parents[2] / path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
