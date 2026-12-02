# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Scope and referents come from the student, even if model planning disagrees."""
import pytest

from app.agent.pipeline import run_search
from app.agent.planner import classify_turn, explicit_departments, ground_department_filters
from app.models import SearchFilters, SearchRequest, TurnPlan


class PlannerOnly:
    def __init__(self, plan):
        self.output = plan

    def plan(self, query, previous_titles):
        return self.output.model_copy(deep=True)


def wrong_plan(query="Find Biology and Chemistry professors researching machine learning"):
    return TurnPlan(intent="new_search", action="retrieve_new", reason="Deliberately incorrect test planner",
                    query_text=query, filters=SearchFilters(record_types=["faculty"], departments=["Biology", "Chemistry"]))


@pytest.mark.parametrize("query,departments", [
    ("I am interested in cell wall, who should I talk to?", []),
    ("I am a CS student interested in machine learning", []),
    ("Find professors studying cell biology", []),
    ("Find molecular biology professors", []),
    ("Find Biology professors researching chemistry", ["biology"]),
    ("Find CS professors", ["computer science"]),
    ("Who in DDS studies language change?", ["data and decision sciences"]),
    ("Find professors from Biology and Chemistry", ["biology", "chemistry"]),
    ("Find CS and Biology professors", ["computer science", "biology"]),
    ("找化学系教授", ["chemistry"]),
    ("Find professors in the Department of Biology", ["biology"]),
])
def test_scope_requires_explicit_search_department(query, departments):
    assert explicit_departments(query) == departments


def test_remove_inferred_scope_without_removing_actual_research_topic():
    plan = wrong_plan("Find Biology professors studying cell biology")
    grounded = ground_department_filters("Find cell biology professors", plan)
    assert grounded.filters.departments == []
    assert "cell biology" in grounded.query_text


def test_bad_model_cannot_exclude_other_departments(catalog, runtime, config, monkeypatch):
    records = catalog.get_many(["faculty-li-xiong", "faculty-ruoxuan-xiong"])
    assert len({r.department for r in records}) == 2
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(r, 1) for r in records])
    config.compass_llm_mode = "auto"
    result = run_search(SearchRequest(query="I am a student interested in machine learning, who should I talk to"),
                        catalog, runtime, config, PlannerOnly(wrong_plan()))
    assert result.plan.filters.departments == []
    assert {r.record.id for r in result.results} == {r.id for r in records}
    assert "biology" not in result.effective_query.casefold()
    assert "chemistry" not in result.effective_query.casefold()


def test_cell_wall_recovery_does_not_repeat_inferred_departments(catalog, runtime, config, monkeypatch):
    monkeypatch.setattr(runtime.index, "search", lambda *args: [])
    config.compass_llm_mode = "auto"
    result = run_search(SearchRequest(query="I am a student interested in cell wall, who should I talk to"),
                        catalog, runtime, config, PlannerOnly(wrong_plan(
                            "Find Biology and Chemistry professors researching cell wall")))
    assert result.plan.filters.departments == []
    assert result.suggested_searches
    assert not any("biology and chemistry" in s.label.casefold() for s in result.suggested_searches)
    assert next(s for s in result.suggested_searches if s.label == "Browse faculty")


def test_explicit_user_department_wins_over_wrong_model_department(catalog, runtime, config, monkeypatch):
    records = catalog.get_many(["faculty-li-xiong", "faculty-fang-liu"])
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(r, 1) for r in records])
    config.compass_llm_mode = "auto"
    plan = wrong_plan("Find Biology professors researching machine learning")
    plan.filters.departments = ["Biology"]
    result = run_search(SearchRequest(query="Find Chemistry professors working on machine learning"),
                        catalog, runtime, config, PlannerOnly(plan))
    assert result.plan.filters.departments == ["chemistry"]
    assert [r.record.id for r in result.results] == ["faculty-fang-liu"]


@pytest.mark.parametrize("query", [
    "Give me their lab websites.", "Show me their lab links.", "Give me his lab website.",
    "Give me her laboratory URL.", "Give me lab websites for the first two results.",
    "Give me lab websites for the top two results.",
])
def test_pronoun_navigation_routes_to_previous_people(query):
    plan = classify_turn(query, True)
    assert plan.intent == "follow_up_on_previous_results"
    assert plan.action == "rerank_existing"
    assert classify_turn(query, False).action == "retrieve_new"


@pytest.mark.parametrize("mode", ["off", "auto"])
def test_their_lab_websites_uses_original_people_without_fresh_recall(mode, catalog, runtime, config, monkeypatch):
    records = catalog.get_many(["faculty-eugene-agichtein", "faculty-youngjoong-kwon"])
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(r, 1) for r in records])
    first = run_search(SearchRequest(query="Find CS professors"), catalog, runtime, config)
    expected = [r.record.id for r in first.results]
    assert len(expected) == 2
    def forbidden(*args, **kwargs):
        pytest.fail("A lab-link follow-up must not search the global index or rerank the people.")
    monkeypatch.setattr(runtime.index, "search", forbidden)
    monkeypatch.setattr(runtime.reranker, "rank", forbidden)
    config.compass_llm_mode = mode
    llm = PlannerOnly(wrong_plan()) if mode == "auto" else None
    result = run_search(SearchRequest(query="Give me their lab websites.", session_id=first.session_id),
                        catalog, runtime, config, llm)
    assert result.plan.intent == "follow_up_on_previous_results"
    assert result.plan.action == "rerank_existing"
    assert result.trace[1].mode == "working_set"
    assert [r.record.id for r in result.results] == expected
    for ranked in first.results:
        record = ranked.record
        assert record.title in result.answer
        if record.lab_url:
            assert str(record.lab_url) in result.answer and str(record.source_url) in result.answer
        else:
            assert "no lab website URL is available" in result.answer


def test_followup_after_comparison_preserves_chosen_pair(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors", top_k=4), catalog, runtime, config)
    selected = [r.record.id for r in first.results[2:4]]
    assert len(selected) == 2
    run_search(SearchRequest(query="Compare selected", action="compare", session_id=first.session_id,
                             selected_record_ids=selected), catalog, runtime, config)
    result = run_search(SearchRequest(query="Give me their lab websites.", session_id=first.session_id),
                        catalog, runtime, config)
    assert [r.record.id for r in result.results] == selected


def test_positional_lab_request_preserves_second_person(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors", top_k=3), catalog, runtime, config)
    result = run_search(SearchRequest(query="Show me the second professor's lab website.", session_id=first.session_id),
                        catalog, runtime, config)
    assert [r.record.id for r in result.results] == [first.results[1].record.id]


@pytest.mark.parametrize("query", [
    "Find Biology professors and their lab websites.",
    "Show machine learning professors and their lab websites.",
    "Find Jinho Choi and give me his lab website.",
    "Give me Jinho Choi and his lab website.",
    "Find upcoming career events.",
])
def test_new_subjects_are_not_mistaken_for_previous_people(query):
    assert classify_turn(query, True).intent == "new_search"


def test_department_switch_does_not_inherit_previous_scope(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors"), catalog, runtime, config)
    second = run_search(SearchRequest(query="Find Biology professors", session_id=first.session_id),
                        catalog, runtime, config)
    assert second.plan.action == "retrieve_new"
    assert second.plan.filters.departments == ["biology"]
    assert second.results and all(r.record.department == "Biology" for r in second.results)
