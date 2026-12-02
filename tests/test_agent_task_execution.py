# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import pytest

from app.agent.evidence import answer_evidence, gather_evidence
from app.agent.pipeline import run_search
from app.agent.planner import classify_turn, resolve_references, search_query_for_plan
from app.agent.verification import enforce_source_checks
from app.models import RankedRecord, SearchRequest, VerificationResult


@pytest.mark.xfail(strict=True, reason="Historical no-filter experiment; superseded by the explicitly restored relevance gate. Kept for provenance, not an active product requirement.")
def test_no_extra_relevance_gate_is_called(catalog, runtime, config, monkeypatch):
    import app.agent.relevance as legacy

    def forbidden(*args, **kwargs):
        pytest.fail("The legacy relevance gate must not run.")

    monkeypatch.setattr(legacy, "relevant_records", forbidden)
    response = run_search(SearchRequest(query="Find CS professors researching medieval Icelandic poetry"),
                          catalog, runtime, config)
    assert response.results
    assert "not confirmed matches" in response.answer
    assert "No relevance gate" in response.trace[2].detail


def test_compare_first_two_preserves_previous_referents(catalog, runtime, config, monkeypatch):
    first = run_search(SearchRequest(query="Find CS professors", top_k=5), catalog, runtime, config)
    assert len(first.results) >= 3

    def forbidden(*args, **kwargs):
        pytest.fail("Positional comparison must not rerank its referents.")

    monkeypatch.setattr(runtime.reranker, "rank", forbidden)
    response = run_search(SearchRequest(query="Compare the first two results and give their official source links.",
                                       session_id=first.session_id), catalog, runtime, config)
    assert [r.record.id for r in response.results] == [r.record.id for r in first.results[:2]]
    for result in first.results[:2]:
        assert result.record.title in response.answer
        assert str(result.record.source_url) in response.answer
    assert first.results[2].record.title not in response.answer
    assert "Difference in the supplied descriptions" in response.answer
    assert response.trace[2].mode == "preserve_referents"


def test_reference_resolution_does_not_substitute_unavailable_positions(catalog):
    ranked = [RankedRecord(record=r, score=1) for r in catalog.list_all()[:3]]
    assert resolve_references("compare first and third", ranked) == [ranked[0], ranked[2]]
    assert resolve_references("the fifth result", ranked) == []
    assert resolve_references("only accessibility", ranked) == ranked


def test_lab_destination_is_evidence_backed_not_a_profile_substitute(catalog, runtime, config, monkeypatch):
    record = catalog.get_many(["faculty-youngjoong-kwon"])[0]
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(record, 1)])
    first = run_search(SearchRequest(query="Find CS faculty"), catalog, runtime, config)
    response = run_search(SearchRequest(query="Which of those has a lab website? Give me the source link.",
                                       session_id=first.session_id), catalog, runtime, config)
    assert str(record.lab_url) in response.answer
    assert str(record.source_url) in response.answer
    assert any(s.link_url == record.lab_url and s.source == "lab_url" for s in response.evidence)
    decision = VerificationResult(status="partially_supported", reason="Catalog evidence only")
    assert enforce_source_checks(response.answer, response.evidence, decision).reason == decision.reason
    bad = response.answer + " https://example.com/invented-lab"
    assert enforce_source_checks(bad, response.evidence, decision).status == "unsupported"


def test_missing_lab_url_is_disclosed(catalog, runtime, config, monkeypatch):
    record = catalog.get_many(["faculty-youngjoong-kwon"])[0].model_copy(update={"lab_url": None})
    monkeypatch.setattr(runtime.index, "search", lambda *args: [(record, 1)])
    first = run_search(SearchRequest(query="Find CS faculty"), catalog, runtime, config)
    response = run_search(SearchRequest(query="Which of those has a lab website?", session_id=first.session_id),
                          catalog, runtime, config)
    assert "no lab website URL is available" in response.answer
    assert str(record.source_url) not in response.answer


def test_bounded_evidence_covers_each_default_candidate(catalog):
    results = [RankedRecord(record=r, score=10-i) for i, r in enumerate(catalog.list_all()[:5])]
    snippets = answer_evidence(gather_evidence("research", results))
    assert len(snippets) == 8
    assert [s.record_id for s in snippets[:5]] == [r.record.id for r in results]


def test_summaries_are_not_formatted_as_literal_quotes(catalog, runtime, config):
    response = run_search(SearchRequest(query="Find Biology faculty"), catalog, runtime, config)
    assert "not necessarily verbatim" in response.answer
    for snippet in response.evidence:
        assert f'"{snippet.source_excerpt}"' not in response.answer


@pytest.mark.parametrize("query,context,expected", [
    ("Find CS faculty researching human-computer interaction and accessibility.", False,
     "human-computer interaction and accessibility"),
    ("Who in Data and Decision Sciences studies language change?", False, "language change"),
    ("Only show those focused on accessibility.", True, "accessibility"),
    ("Find CS professors", False, "Find CS professors"),
    ("Find CS professors studying privacy without collecting personal data", False,
     "privacy without collecting personal data"),
])
def test_plan_separates_instructions_but_preserves_topic_and_negation(query, context, expected):
    assert search_query_for_plan(query, classify_turn(query, context)) == expected
