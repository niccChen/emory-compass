# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from datetime import datetime
from zoneinfo import ZoneInfo

from app.agent.pipeline import run_search
from app.agent.planner import classify_turn
from app.agent.search_recovery import suggested_searches
from app.models import SearchRequest


NOW = datetime(2026, 10, 21, tzinfo=ZoneInfo("America/New_York"))


def test_cell_wall_suggestions_are_explicit_broader_scopes_in_catalog(catalog):
    query = "Find professors studying cell wall"
    options = suggested_searches(query, classify_turn(query, False), catalog.list_all(), NOW)
    labels = [option.label for option in options]
    assert "Explore cell biology" in labels
    assert "Explore molecular biology" in labels
    assert "Explore plant biology" not in labels  # The active catalog has no such phrase.
    assert all("cell wall" not in option.query for option in options)
    assert all("may not cover" in option.explanation for option in options if option.label.startswith("Explore"))


def test_topic_suggestions_respect_explicit_department(catalog):
    query = "Find CS professors studying cell wall"
    options = suggested_searches(query, classify_turn(query, False), catalog.list_all(), NOW)
    assert options
    assert all("computer science" in option.query for option in options)
    assert not any("cell biology" in option.query for option in options)


def test_no_catalog_means_no_invented_suggestions():
    query = "Find professors studying cell wall"
    assert suggested_searches(query, classify_turn(query, False), [], NOW) == []


def test_expired_events_suggest_alternative_not_old_events(catalog):
    query = "Show upcoming career events"
    options = suggested_searches(query, classify_turn(query, False), catalog.list_all(), NOW)
    assert options and options[0].label == "Explore career resources"
    assert "different starting point" in options[0].explanation


def test_empty_search_explains_limits_without_generating_claims(catalog, runtime, config, monkeypatch):
    monkeypatch.setattr(runtime.index, "search", lambda *args: [])
    result = run_search(SearchRequest(query="Find professors studying cell wall"), catalog, runtime, config, now=NOW)
    assert not result.results and not result.evidence
    assert "current catalog" in result.answer and "doesn’t mean" in result.answer
    assert result.suggested_searches
    assert result.verification.status == "unsupported"


def test_recovery_click_performs_fresh_recall_not_empty_working_set(catalog, runtime, config, monkeypatch):
    first = run_search(SearchRequest(query="Find CS professors"), catalog, runtime, config, now=NOW)
    assert first.results
    original_search = runtime.index.search
    monkeypatch.setattr(runtime.index, "search", lambda *args: [])
    empty = run_search(SearchRequest(query="Find professors studying cell wall", session_id=first.session_id),
                       catalog, runtime, config, now=NOW)
    assert not empty.results
    option = next(option for option in empty.suggested_searches if "cell biology" in option.query)
    monkeypatch.setattr(runtime.index, "search", original_search)
    broader = run_search(SearchRequest(query=option.query, session_id=empty.session_id, action="new_search"),
                         catalog, runtime, config, now=NOW)
    assert broader.session_id == first.session_id
    assert broader.plan.intent == "new_search" and broader.plan.action == "retrieve_new"
    assert broader.trace[1].mode == "faiss"
    assert broader.results
    assert not broader.suggested_searches


def test_successful_search_does_not_get_empty_state_actions(catalog, runtime, config):
    result = run_search(SearchRequest(query="Find Eugene Agichtein"), catalog, runtime, config, now=NOW)
    assert result.results
    assert result.suggested_searches == []


def test_empty_refinement_keeps_results_and_explains_its_scope(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors"), catalog, runtime, config, now=NOW)
    response = run_search(SearchRequest(query="medieval Icelandic poetry", session_id=first.session_id, action="refine"),
                          catalog, runtime, config, now=NOW)
    assert not response.results
    assert "within these results" in response.answer and "previous results are still available" in response.answer
