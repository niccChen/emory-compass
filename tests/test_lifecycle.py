# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.agent.pipeline import run_search
from app.agent.retrieval import filter_records
from app.main import app, get_catalog
from app.models import OpportunityRecord, SearchFilters, SearchRequest
from app.services.catalog import CatalogRepository
from app.services.lifecycle import EMORY_TIMEZONE, get_current_time, get_lifecycle_status, to_catalog_response
from app.settings import get_settings


NOW = datetime(2026, 10, 5, 12, tzinfo=EMORY_TIMEZONE)


def make_record(catalog, **changes):
    payload = catalog.list_all()[0].model_dump()
    payload.update(changes)
    return OpportunityRecord.model_validate(payload)


@pytest.mark.parametrize("record_type", ["academic_event", "career_event"])
@pytest.mark.parametrize("start_hours,end_hours,expected", [(1, 2, "active"), (-1, 1, "active"),
                                                            (-2, 0, "expired"), (-2, -1, "expired")])
def test_event_lifecycle(catalog, record_type, start_hours, end_hours, expected):
    record = make_record(catalog, record_type=record_type, event_start=NOW + timedelta(hours=start_hours),
                         event_end=NOW + timedelta(hours=end_hours))
    assert get_lifecycle_status(record, NOW) == expected


@pytest.mark.parametrize("record_type", ["faculty", "career_resource"])
@pytest.mark.parametrize("age,expected", [(0, "active"), (45, "active"), (46, "stale")])
def test_non_event_reverification(catalog, record_type, age, expected):
    record = make_record(catalog, record_type=record_type, last_verified_at=NOW.date() - timedelta(days=age))
    assert get_lifecycle_status(record, NOW) == expected


def test_verification_age_uses_emory_calendar_date(catalog):
    record = make_record(catalog, last_verified_at=date(2026, 8, 21))
    assert get_lifecycle_status(record, datetime(2026, 10, 6, 3, 59, tzinfo=timezone.utc)) == "active"
    assert get_lifecycle_status(record, datetime(2026, 10, 6, 4, tzinfo=timezone.utc)) == "stale"


def test_status_is_recomputed_without_changing_source_record(catalog):
    record = make_record(catalog, last_verified_at=NOW.date() - timedelta(days=45))
    original = record.model_dump()
    assert to_catalog_response(record, NOW).lifecycle_status == "active"
    assert to_catalog_response(record, NOW + timedelta(days=1)).lifecycle_status == "stale"
    assert record.model_dump() == original
    assert "lifecycle_status" not in record.model_dump()
    refreshed = make_record(catalog, last_verified_at=NOW.date())
    assert get_lifecycle_status(refreshed, NOW) == "active"


@pytest.mark.parametrize("record_type", ["academic_event", "career_event"])
@pytest.mark.parametrize("changes,message", [
    ({"event_end": None}, "require event_end"),
    ({"event_start": NOW, "event_end": NOW - timedelta(seconds=1)}, "earlier than event_start"),
    ({"event_end": datetime(2026, 10, 5)}, "timezone offset"),
    ({"event_start": datetime(2026, 10, 5)}, "timezone offset"),
])
def test_invalid_event_dates(catalog, record_type, changes, message):
    fields = {"record_type": record_type, "event_start": NOW, "event_end": NOW + timedelta(hours=1)}
    fields.update(changes)
    with pytest.raises(ValidationError, match=message):
        make_record(catalog, **fields)


def test_event_expiration_compares_instants_across_offsets(catalog):
    record = make_record(catalog, record_type="career_event", event_start="2026-10-05T15:00:00Z",
                         event_end="2026-10-05T16:00:00Z")
    assert get_lifecycle_status(record, NOW) == "expired"
    with pytest.raises(ValueError, match="timezone offset"):
        get_lifecycle_status(record, NOW.replace(tzinfo=None))


def test_event_spanning_daylight_saving_fallback(catalog):
    start = datetime(2026, 11, 1, 1, 45, tzinfo=EMORY_TIMEZONE, fold=0)
    end = datetime(2026, 11, 1, 1, 30, tzinfo=EMORY_TIMEZONE, fold=1)
    record = make_record(catalog, record_type="academic_event", event_start=start, event_end=end)
    assert get_lifecycle_status(record, start) == "active"
    assert get_lifecycle_status(record, end) == "expired"


@pytest.fixture
def lifecycle_catalog(catalog):
    return CatalogRepository([
        make_record(catalog, id="active", last_verified_at=NOW.date()),
        make_record(catalog, id="stale", record_type="career_resource", last_verified_at=date(2026, 8, 20)),
        make_record(catalog, id="expired", record_type="career_event", event_start=NOW - timedelta(hours=2),
                    event_end=NOW),
        make_record(catalog, id="ongoing", record_type="academic_event", event_start=NOW - timedelta(hours=1),
                    event_end=NOW + timedelta(hours=1)),
    ])


@pytest.fixture
def lifecycle_client(lifecycle_catalog):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_catalog] = lambda: lifecycle_catalog
    app.dependency_overrides[get_current_time] = lambda: NOW
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_catalog_api_hides_expired_and_retains_stale(lifecycle_client, lifecycle_catalog):
    response = lifecycle_client.get("/api/catalog")
    assert response.status_code == 200
    assert {r["id"]: r["lifecycle_status"] for r in response.json()} == {
        "active": "active", "stale": "stale", "ongoing": "active"}
    full = lifecycle_client.get("/api/catalog?include_expired=true")
    assert full.status_code == 200
    assert {r["id"]: r["lifecycle_status"] for r in full.json()}["expired"] == "expired"
    assert len(lifecycle_catalog.list_all()) == 4
    assert lifecycle_client.get("/api/health").json() == {
        "status": "ok", "catalog_records": 4, "visible_records": 3,
        "stale_records": 1, "expired_records": 1, "mode": "source-grounded",
        "catalog_source": get_settings().compass_catalog_source}
    app.dependency_overrides[get_current_time] = lambda: NOW + timedelta(hours=1)
    assert {r["id"] for r in lifecycle_client.get("/api/catalog").json()} == {"active", "stale"}


def test_upcoming_filter_excludes_ongoing_events(lifecycle_catalog, catalog):
    future = make_record(catalog, id="future", record_type="career_event", event_start=NOW + timedelta(hours=1),
                         event_end=NOW + timedelta(hours=2))
    records = [*lifecycle_catalog.list_all(), future]
    assert {r.id for r in filter_records(records, SearchFilters(), NOW)} == {"active", "stale", "ongoing", "future"}
    filters = SearchFilters(record_types=["academic_event", "career_event"], upcoming_only=True)
    assert [r.id for r in filter_records(records, filters, NOW)] == ["future"]


def test_search_api_returns_lifecycle_and_followup_rechecks_expiration(lifecycle_client, runtime, catalog,
                                                                     config, monkeypatch):
    # Use the real pipeline and reranker with a fixed recall pool containing one event.
    ongoing = make_record(catalog, id="ongoing", record_type="academic_event", event_start=NOW - timedelta(hours=1),
                          event_end=NOW + timedelta(hours=1))
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(ongoing, 0.9)])
    import app.main as main_module
    monkeypatch.setattr(main_module, "run_search",
                        lambda request, repo, settings, now: run_search(request, repo, runtime, config, now=now))
    first = lifecycle_client.post("/api/search", json={"query": "academic event"})
    assert first.status_code == 200
    result = first.json()
    assert result["results"][0]["record"]["lifecycle_status"] == "active"

    def unexpected(*args):
        pytest.fail("Follow-ups must use the previous working set.")

    monkeypatch.setattr(runtime.index, "search", unexpected)
    app.dependency_overrides[get_current_time] = lambda: NOW + timedelta(hours=1)
    followup = lifecycle_client.post("/api/search", json={"query": "Show those results", "session_id": result["session_id"]})
    assert followup.status_code == 200
    assert followup.json()["results"] == []
    assert followup.json()["evidence"] == []
