# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from app.models import OpportunityRecord

if TYPE_CHECKING:
    from app.settings import Settings


# Columns of public.catalog_records that map one-to-one onto OpportunityRecord fields.
CATALOG_COLUMNS = (
    "id", "record_type", "title", "organization", "department", "summary", "tags", "audience",
    "event_start", "event_end", "location", "source_name", "source_url", "source_excerpt",
    "contact_url", "registration_url", "lab_url", "personal_url", "profile_url", "last_verified_at",
    "source_passages", "added_on",
)


class CatalogRepository:
    """Read-only catalog used by search, loaded once from JSON or Supabase Postgres."""

    def __init__(self, records: list[OpportunityRecord]):
        self._records = records
        self._by_id = {record.id: record for record in records}

    def list_all(self) -> list[OpportunityRecord]:
        return list(self._records)

    def get_many(self, record_ids: list[str]) -> list[OpportunityRecord]:
        return [self._by_id[item_id] for item_id in record_ids if item_id in self._by_id]


@lru_cache(maxsize=4)
def load_catalog(path: str) -> CatalogRepository:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    records = [OpportunityRecord.model_validate(item) for item in payload]
    return CatalogRepository(records)


def record_from_row(row: dict) -> OpportunityRecord:
    return OpportunityRecord.model_validate({column: row[column] for column in CATALOG_COLUMNS})


@lru_cache(maxsize=2)
def load_postgres_catalog(db_url: str) -> CatalogRepository:
    """Published catalog_records, ordered by id so the index fingerprint is stable across loads."""
    if not db_url:
        raise ValueError("COMPASS_CATALOG_SOURCE=postgres needs SUPABASE_DB_URL.")
    import psycopg
    from psycopg.rows import dict_row

    query = f"select {', '.join(CATALOG_COLUMNS)} from public.catalog_records where published order by id"
    with psycopg.connect(db_url, connect_timeout=15, row_factory=dict_row) as conn:
        rows = conn.execute(query).fetchall()
    if not rows:
        raise ValueError("No published catalog records in Postgres; run scripts/load_supabase.py.")
    return CatalogRepository([record_from_row(row) for row in rows])


def catalog_for(settings: Settings) -> CatalogRepository:
    """The configured catalog; the API, agent runtime and asset preparation all use this."""
    if settings.compass_catalog_source == "postgres":
        return load_postgres_catalog(settings.supabase_db_url)
    return load_catalog(str(settings.catalog_path()))
