# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import pytest

from app.agent.pipeline import run_search
from app.models import SearchRequest


def test_multitopic_discovery_keeps_accessibility_for_followup(catalog, runtime, config, monkeypatch):
    records = catalog.get_many(["faculty-kristin-williams", "faculty-dishita-turakhia", "faculty-youngjoong-kwon"])
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(r, 1.0) for r in records])
    first = run_search(SearchRequest(query="Find CS faculty researching human-computer interaction and accessibility."),
                       catalog, runtime, config)
    assert "faculty-kristin-williams" in {r.record.id for r in first.results}
    response = run_search(SearchRequest(query="Only show those focused on accessibility.", session_id=first.session_id),
                          catalog, runtime, config)
    assert [r.record.id for r in response.results] == ["faculty-kristin-williams"]


def test_comparison_resolves_first_pair_before_gate(catalog, runtime, config, monkeypatch):
    first = run_search(SearchRequest(query="Find Biology professors", top_k=4), catalog, runtime, config)
    assert len(first.results) == 4

    def forbidden(*args, **kwargs):
        pytest.fail("A comparison must not re-filter or rerank its selected subjects.")

    monkeypatch.setattr("app.agent.pipeline.relevant_records", forbidden)
    monkeypatch.setattr(runtime.reranker, "rank", forbidden)
    response = run_search(SearchRequest(query="Compare the first two results and give their official source links.",
                                       session_id=first.session_id), catalog, runtime, config)
    assert [r.record.id for r in response.results] == [r.record.id for r in first.results[:2]]
    assert "Relevance gate=comparison_referents" in response.trace[2].detail
    assert "Difference in the supplied descriptions" in response.answer


def test_new_topic_is_not_rescued_by_profile_interests(catalog, runtime, config):
    from test_relevance import UnrelatedEncoder
    runtime.reranker.encoder = UnrelatedEncoder()
    response = run_search(SearchRequest(query="Find CS professors researching medieval Icelandic poetry",
                                       profile_interests=["machine learning", "accessibility"]),
                          catalog, runtime, config)
    assert not response.results
    assert response.verification.status == "unsupported"


def test_navigation_keeps_referents_and_actual_lab_links(catalog, runtime, config, monkeypatch):
    record = catalog.get_many(["faculty-youngjoong-kwon"])[0]
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(record, 1.0)])
    first = run_search(SearchRequest(query="Find CS faculty studying human digitization and telepresence"),
                       catalog, runtime, config)
    response = run_search(SearchRequest(query="Which of those has a lab website? Give me the source link.",
                                       session_id=first.session_id), catalog, runtime, config)
    assert [r.record.id for r in response.results] == [record.id]
    assert str(record.lab_url) in response.answer
    assert str(record.source_url) in response.answer
    assert response.trace[1].mode == "working_set"
