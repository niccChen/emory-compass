from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.models import OpportunityRecord


class CatalogRepository:
    """Read-only catalog used by search; Supabase will replace the JSON source in production."""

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

