# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import numpy as np
import pytest

from app.agent.pipeline import run_search
from app.agent.relevance import relevant_records, topic_query, topic_clauses
from app.agent.planner import extract_filters
from app.models import SearchFilters, SearchRequest


class UnrelatedEncoder:
    # No lexical match should be rescued by accidental test-encoder hash collisions.
    def encode(self, texts):
        return np.array([[1., 0.]] + [[0., 1.]] * (len(texts) - 1))


@pytest.mark.parametrize("query", ["Find CS professors", "Show upcoming academic seminars",
                                  "Find Data & Decision Sciences professors", "Compare the top two"])
def test_browsing_has_no_topic(query):
    assert not topic_query(query, extract_filters(query))


def test_topic_excludes_generic_and_department_words():
    q = "Find CS professors working on medieval Icelandic poetry"
    assert topic_query(q, extract_filters(q)) == "medieval icelandic poetry"
    assert topic_query("Find CS professors studying NLP", extract_filters("CS")) == "natural language processing"


def test_fewer_than_requested_and_unrelated_singleton(catalog):
    records = catalog.list_all()
    selected = relevant_records("information retrieval", records, SearchFilters(), UnrelatedEncoder())
    assert selected and len(selected) < 5
    assert all("information retrieval" in r.searchable_text.lower() for r in selected)
    assert not relevant_records("medieval Icelandic poetry", [records[0]], SearchFilters(), UnrelatedEncoder())


def test_one_word_of_two_word_topic_is_insufficient(catalog):
    r = catalog.list_all()[0].model_copy(update={"title": "Quantum lab", "summary": "Quantum physics",
         "tags": [], "source_excerpt": "Quantum physics", "source_passages": []})
    assert not relevant_records("quantum archaeology", [r], SearchFilters(), UnrelatedEncoder())


def test_semantic_paraphrase_can_pass_without_shared_words(catalog):
    class SimilarEncoder:
        def encode(self, texts):
            return np.array([[1., 0.]] * len(texts))
    r = catalog.list_all()[0]
    assert relevant_records("computers understanding human language", [r], SearchFilters(), SimilarEncoder()) == [r]


def test_no_match_stops_generation_and_does_not_pollute_session(catalog, runtime, config):
    runtime.reranker.encoder = UnrelatedEncoder()
    response = run_search(SearchRequest(query="Find CS professors researching medieval Icelandic poetry"),
                          catalog, runtime, config)
    assert not response.results and not response.evidence and not response.alignment
    assert response.verification.status == "unsupported"
    assert "direct match in the current catalog" in response.answer
    assert "doesn’t mean" in response.answer
    next_response = run_search(SearchRequest(query="Compare the top two", session_id=response.session_id),
                               catalog, runtime, config)
    assert next_response.plan.action == "retrieve_new"


def test_followup_topic_is_checked_without_old_profile_terms(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors"), catalog, runtime, config)
    assert first.results
    runtime.reranker.encoder = UnrelatedEncoder()
    response = run_search(SearchRequest(query="Which of those studies medieval Icelandic poetry?",
                          session_id=first.session_id), catalog, runtime, config)
    assert not response.results
    assert response.trace[1].mode == "working_set"


def test_resume_request_preserves_resource(catalog):
    query = "Help me write a resume"
    results = relevant_records(query, catalog.list_all(), extract_filters(query), UnrelatedEncoder())
    assert any("resume" in r.title.lower() for r in results)


@pytest.mark.parametrize("query,expected", [
    ("Only show those focused on accessibility.", "accessibility"),
    ("Which of those has a lab website? Give me the source link.", ""),
    ("Which of those studies medieval Icelandic poetry?", "medieval icelandic poetry"),
    ("Only show those studying quantum archaeology and give their official links.", "quantum archaeology"),
])
def test_context_topic_removes_navigation_not_research_constraints(query, expected):
    assert topic_query(query, extract_filters(query), contextual=True) == expected


def test_context_stopwords_do_not_change_fresh_search():
    query = "Find research about website accessibility"
    assert topic_query(query, extract_filters(query)) == "website accessibility"


@pytest.mark.parametrize("query", [
    "Compare the first two results and give their official source links.",
    "Which of those has a lab website? Give me the source link.",
])
def test_navigation_followups_keep_nonempty_working_set(query, catalog, runtime, config, monkeypatch):
    first = run_search(SearchRequest(query="Find CS professors", top_k=2), catalog, runtime, config)
    assert len(first.results) == 2
    runtime.reranker.encoder = UnrelatedEncoder()

    def unexpected(*args, **kwargs):
        pytest.fail("Navigation follow-ups must not search the global index.")

    monkeypatch.setattr(runtime.index, "search", unexpected)
    response = run_search(SearchRequest(query=query, session_id=first.session_id), catalog, runtime, config)
    assert {r.record.id for r in response.results} == {r.record.id for r in first.results}
    assert response.evidence
    assert response.trace[1].mode == "working_set"


def test_aspect_followup_keeps_match_but_rejects_unrelated_records(catalog, runtime, config, monkeypatch):
    records = catalog.get_many(["faculty-kristin-williams", "faculty-youngjoong-kwon"])
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(r, 1.0) for r in records])
    first = run_search(SearchRequest(query="Find CS professors", top_k=2), catalog, runtime, config)
    assert len(first.results) == 2
    runtime.reranker.encoder = UnrelatedEncoder()
    response = run_search(SearchRequest(query="Only show those focused on accessibility.",
                                       session_id=first.session_id), catalog, runtime, config)
    assert [r.record.id for r in response.results] == ["faculty-kristin-williams"]
    assert response.trace[1].mode == "working_set"


def test_llm_planned_navigation_uses_same_context_gate(catalog, runtime, config):
    from app.agent.planner import classify_turn
    first = run_search(SearchRequest(query="Find CS professors", top_k=2), catalog, runtime, config)

    class PlannerOnly:
        def plan(self, query, previous_titles):
            return classify_turn(query, bool(previous_titles))

    config.compass_llm_mode = "auto"
    response = run_search(SearchRequest(query="Which of those has a lab website? Also tell me whether student openings are confirmed.",
                                       session_id=first.session_id), catalog, runtime, config, PlannerOnly())
    assert response.trace[0].mode == "llm+fact_context_guard"
    assert {r.record.id for r in response.results} == {r.record.id for r in first.results}


def test_short_explicit_topic_is_not_drowned_out(catalog):
    query = "Find CS faculty researching human-computer interaction and accessibility."
    records = catalog.get_many(["faculty-kristin-williams", "faculty-youngjoong-kwon"])
    assert [r.id for r in relevant_records(query, records, extract_filters(query), UnrelatedEncoder())] == ["faculty-kristin-williams"]


def test_department_conjunction_does_not_become_topic_clause():
    query = "Find Data and Decision Sciences faculty studying language change and network science"
    assert topic_clauses(query, extract_filters(query)) == [{"language", "change"}, {"network", "science"}]


def test_handshake_registration_guide_is_not_an_event_listing(catalog, runtime, config):
    query = "Where do I register for career events through Handshake?"
    assert extract_filters(query).record_types == ["career_resource"]
    assert extract_filters("Upcoming career events on Handshake").record_types == ["career_event"]
    response = run_search(SearchRequest(query=query), catalog, runtime, config)
    assert "resource-handshake-events" in {r.record.id for r in response.results}


@pytest.mark.parametrize("evidence", ["optimal allocation of vaccines", "optimal control of systems",
                                        "optimisation algorithms", "optimizing resource use"])
def test_optimization_terms_preserve_applied_matches(catalog, evidence):
    r = catalog.list_all()[0].model_copy(update=dict(title='Research profile', summary='', tags=[],
        source_excerpt=evidence, source_passages=[]))
    assert relevant_records('optimization', [r], SearchFilters(), UnrelatedEncoder()) == [r]


@pytest.mark.parametrize("evidence", ["optimal student experience", "operations management",
                                        "machine learning", "suboptimal allocation"])
def test_optimization_does_not_match_generic_nearby_topics(catalog, evidence):
    r = catalog.list_all()[0].model_copy(update=dict(title='Research profile', summary='', tags=[],
        source_excerpt=evidence, source_passages=[]))
    assert not relevant_records('optimization', [r], SearchFilters(), UnrelatedEncoder())


def test_optimization_keeps_specific_topic_and_department_constraints(catalog):
    from app.agent.retrieval import filter_records
    r = catalog.list_all()[0].model_copy(update=dict(title='Research profile', summary='', tags=[],
        department='Computer Science', source_excerpt='optimal allocation of vaccines', source_passages=[]))
    assert not relevant_records('quantum optimization', [r], SearchFilters(), UnrelatedEncoder())
    assert not filter_records([r], extract_filters('Find DDS professors working on optimization'))
