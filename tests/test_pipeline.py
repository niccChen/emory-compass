from pathlib import Path

from app.agent.pipeline import run_search
from app.models import SearchRequest
from app.services.catalog import load_catalog


CATALOG = Path(__file__).resolve().parents[1] / "backend" / "data" / "seed_catalog.json"


def test_faculty_search_is_source_grounded():
    response = run_search(
        SearchRequest(query="Find CS professors working on natural language processing", top_k=3),
        load_catalog(str(CATALOG)),
    )
    assert response.plan.intent == "faculty_search"
    assert response.results
    assert all(item.record.record_type == "faculty" for item in response.results)
    assert response.verification.status == "supported"


def test_follow_up_filters_working_set():
    catalog = load_catalog(str(CATALOG))
    first = run_search(SearchRequest(query="Find research faculty in CS"), catalog)
    second = run_search(
        SearchRequest(query="Compare the top two", session_id=first.session_id, top_k=2),
        catalog,
    )
    assert second.plan.intent == "compare_previous_results"
    assert len(second.results) == 2
    assert second.verification.status == "supported"


def test_internship_query_routes_to_resources_and_events():
    response = run_search(
        SearchRequest(query="Show internship and Handshake resources", top_k=5),
        load_catalog(str(CATALOG)),
    )
    assert response.plan.intent == "career_resource_search"
    assert all(item.record.record_type in {"career_resource", "career_event"} for item in response.results)
