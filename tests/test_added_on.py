# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""added_on marks when a record joined the catalog; it drives "New for you" alerts only."""
from datetime import date

from fastapi.testclient import TestClient

from app.agent.persistent_index import catalog_fingerprint
from app.main import app, get_catalog
from app.models import OpportunityRecord
from app.services.catalog import CATALOG_COLUMNS, CatalogRepository


def test_added_on_is_optional_and_parsed(catalog):
    payload = catalog.list_all()[0].model_dump()
    assert OpportunityRecord.model_validate(payload).added_on is None
    payload["added_on"] = "2026-11-09"
    assert OpportunityRecord.model_validate(payload).added_on == date(2026, 11, 9)


def test_added_on_does_not_change_the_search_index_fingerprint(catalog):
    records = catalog.list_all()
    stamped = [record.model_copy(update={"added_on": date(2026, 11, 9)}) for record in records]
    assert catalog_fingerprint(stamped) == catalog_fingerprint(records)


def test_catalog_api_returns_added_on(catalog):
    first = catalog.list_all()[0].model_copy(update={"added_on": date(2026, 11, 9)})
    app.dependency_overrides[get_catalog] = lambda: CatalogRepository([first])
    try:
        body = TestClient(app).get("/api/catalog?include_expired=true").json()
    finally:
        app.dependency_overrides.pop(get_catalog, None)
    assert body[0]["added_on"] == "2026-11-09"


def test_postgres_catalog_reads_added_on():
    assert "added_on" in CATALOG_COLUMNS
