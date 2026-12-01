# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import os
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from app.services.catalog import CATALOG_COLUMNS, catalog_for, load_catalog, load_postgres_catalog, record_from_row
from app.settings import Settings


ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = str(ROOT / "backend/data/seed_catalog.json")


def test_default_catalog_source_is_postgres():
    assert Settings(_env_file=None).compass_catalog_source == "postgres"


def test_json_source_reads_the_bundled_file():
    config = Settings(_env_file=None, compass_catalog_source="json")
    assert catalog_for(config) is load_catalog(str(config.catalog_path()))


def test_postgres_source_requires_a_database_url():
    with pytest.raises(ValueError, match="SUPABASE_DB_URL"):
        load_postgres_catalog("")


def test_row_maps_to_opportunity_record():
    row = {column: None for column in CATALOG_COLUMNS}
    row.update(id="career-x", record_type="career_event", title="Fair", organization="Emory CPD",
               summary="A fair.", tags=["jobs"], audience=[], source_passages=[],
               event_start=datetime(2026, 10, 6, 15, tzinfo=timezone.utc),
               event_end=datetime(2026, 10, 6, 17, tzinfo=timezone.utc), source_name="CPD",
               source_url="https://cpd.emory.edu/events/", source_excerpt="Open to all.",
               last_verified_at=date(2026, 10, 6))
    record = record_from_row(row)
    assert record.id == "career-x" and record.event_end.tzinfo is not None


@pytest.mark.skipif(os.environ.get("COMPASS_TEST_POSTGRES") != "1",
                    reason="Set COMPASS_TEST_POSTGRES=1 (and SUPABASE_DB_URL) to compare against the live database.")
def test_postgres_catalog_matches_json():
    db_url = os.environ.get("SUPABASE_DB_URL") or Settings().supabase_db_url
    postgres = {r.id: r for r in load_postgres_catalog(db_url).list_all()}
    json_records = {r.id: r for r in load_catalog(JSON_PATH).list_all()}
    assert postgres.keys() == json_records.keys()
    # Timestamps come back in UTC; aware datetimes compare by instant, so records must be equal.
    assert [i for i in json_records if postgres[i] != json_records[i]] == []


def test_api_reports_unavailable_catalog_database_as_503():
    from fastapi.testclient import TestClient

    from app.main import app
    from app.settings import get_settings

    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, compass_catalog_source="postgres", supabase_db_url="")
    try:
        with TestClient(app) as client:
            response = client.get("/api/catalog")
        assert response.status_code == 503
        assert "COMPASS_CATALOG_SOURCE=json" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()
