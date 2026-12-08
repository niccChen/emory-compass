# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import json

import pytest
from fastapi.testclient import TestClient

from app.agent.evidence import build_requirement_chart, decompose_query_heuristic, gather_evidence, rank_candidate_segments
from app.agent.pipeline import run_search
from app.agent.planner import classify_turn, enrich_query_with_context
from app.agent.runtime import AssetError
from app.agent.verification import enforce_source_checks, verify_evidence_heuristic
from app.models import QueryRequirement, RankedRecord, SearchRequest, TurnPlan, VerificationResult


def test_full_agent_uses_persistent_recall_learned_ranking_alignment(catalog, runtime, config):
    response = run_search(SearchRequest(query="Find CS professors researching information retrieval and recommender systems", top_k=3),
                          catalog, runtime, config)
    assert [s.stage for s in response.trace] == ["plan", "recall", "rerank", "align", "synthesise", "verify"]
    assert response.trace[1].mode == "faiss"
    assert "requested=12" in response.trace[1].detail
    assert response.trace[2].mode == "learned_linear"
    assert response.results[0].record.id == "faculty-eugene-agichtein"
    assert all(r.record.record_type == "faculty" for r in response.results)
    assert len(response.alignment) == len(response.results) * len(response.requirements)
    assert all(r.features.keys() == {"dense_score", "bm25_score", "field_lexical_score"} for r in response.results)
    assert response.verification.mode == "heuristic"
    assert any("LLM" in warning for warning in response.warnings)
    assert any("illustrative" in warning for warning in response.warnings)


def test_department_filter_applies_before_recall_truncation(catalog, runtime, config):
    # With many departments, no CS record may rank in the unfiltered top 12; the filter must still find them.
    response = run_search(SearchRequest(query="Find CS research faculty", top_k=2), catalog, runtime, config)
    assert response.results
    assert all(r.record.department == "Computer Science" for r in response.results)


def test_comparison_and_aspect_filter_never_recall_outside_working_set(catalog, runtime, config, monkeypatch):
    first = run_search(SearchRequest(query="Find CS research faculty", top_k=2), catalog, runtime, config)
    def unexpected(*args, **kwargs):
        pytest.fail("Follow-up must not search the global index.")
    monkeypatch.setattr(runtime.index, "search", unexpected)
    for query in ["Compare the top two", "Which of those focuses on text mining?"]:
        next_response = run_search(SearchRequest(query=query, session_id=first.session_id), catalog, runtime, config)
        assert {r.record.id for r in next_response.results} <= {r.record.id for r in first.results}
        assert next_response.trace[1].mode == "working_set"
        assert next_response.plan.action == "rerank_existing"


def test_sessions_are_isolated(catalog, runtime, config):
    first = run_search(SearchRequest(query="Find CS professors"), catalog, runtime, config)
    second = run_search(SearchRequest(query="Compare the top two"), catalog, runtime, config)
    assert first.session_id != second.session_id
    assert second.plan.action == "retrieve_new"


def test_similar_and_combination_queries_enrich_context(catalog):
    results = [RankedRecord(record=catalog.list_all()[0], score=0.9)]
    for query, intent in [("Similar to this professor", "similar_opportunity_search"),
                           ("Combine this with medical informatics", "combination_exploration")]:
        plan = classify_turn(query, True)
        assert plan.intent == intent
        assert plan.action == "retrieve_new"
        assert results[0].record.title in enrich_query_with_context(query, plan, results)


def test_unknown_eligibility_does_not_pass_alignment(catalog):
    results = [RankedRecord(record=catalog.list_all()[0], score=1)]
    requirements = decompose_query_heuristic("Research in conversational AI; no previous experience required")
    chart = build_requirement_chart(requirements, results)
    row = next(r for r in chart if "experience" in r.requirement_text)
    assert verify_evidence_heuristic(row).status == "unsupported"


def test_short_profile_matching_prose_outranks_unrelated_title(catalog):
    ranked = rank_candidate_segments("information retrieval", catalog.get_many(["faculty-eugene-agichtein"])[0])
    assert ranked[0][0] != "title"
    assert "information retrieval" in ranked[0][1].lower()
    assert ranked[0][2] > 0


def test_empty_results_are_not_claimed_verified(catalog, runtime, config, monkeypatch):
    # Force an empty recall pool so adding departments cannot change this scenario.
    monkeypatch.setattr(runtime.index, "search", lambda *args: [])
    response = run_search(SearchRequest(query="Find research faculty"), catalog, runtime, config)
    assert not response.results
    assert response.verification.status == "unsupported"


def test_fabricated_citations_override_positive_judge(catalog):
    snippets = gather_evidence("research", [RankedRecord(record=catalog.list_all()[0], score=1)])
    decision = VerificationResult(status="supported", reason="Looks right", mode="llm")
    bad = "Guaranteed funding [invented source](https://example.com/fake)"
    assert enforce_source_checks(bad, snippets, decision).status == "unsupported"


class FakeLLM:
    def __init__(self):
        self.calls = []

    def plan(self, query, previous_titles):
        self.calls.append("plan")
        return TurnPlan(intent="new_search", action="retrieve_new", reason="test", query_text=query)

    def decompose(self, query):
        self.calls.append("decompose")
        return [QueryRequirement(label="R1", text="information retrieval")]

    def verify_evidence(self, row):
        self.calls.append("verify_evidence")
        return VerificationResult(status="partially_supported", reason="Some conditions are absent.", mode="llm")

    def answer(self, query, plan, snippets, chart):
        self.calls.append("answer")
        self.answer_snippets = snippets
        assert chart
        s = snippets[0]
        return f"{s.title}: {s.source_excerpt} [{s.citation}]({s.source_url})"

    def verify_answer(self, query, answer, snippets):
        self.calls.append("verify_answer")
        assert snippets == self.answer_snippets
        return VerificationResult(status="partially_supported", reason="One requested condition is not established.", mode="llm")


def test_llm_planning_decomposition_synthesis_and_two_verifiers(catalog, runtime, config):
    llm = FakeLLM()
    config.compass_llm_mode = "auto"
    response = run_search(SearchRequest(query="information retrieval", top_k=2), catalog, runtime, config, llm)
    assert response.results
    assert llm.calls == ["plan", "decompose"] + ["verify_evidence"] * len(response.alignment) + ["answer", "verify_answer"]
    assert response.verification.mode == "llm"
    assert response.verification.status == "partially_supported"
    assert all(r.verification_mode == "llm" for r in response.alignment)


def test_llm_failure_is_visible_and_required_mode_fails(catalog, runtime, config):
    class BrokenLLM(FakeLLM):
        def plan(self, *args):
            raise TimeoutError("test")
    config.compass_llm_mode = "auto"
    response = run_search(SearchRequest(query="information retrieval"), catalog, runtime, config, BrokenLLM())
    assert response.trace[0].mode == "heuristic"
    assert any("planning failed" in warning for warning in response.warnings)
    config.compass_llm_mode = "required"
    with pytest.raises(AssetError, match="no heuristic"):
        run_search(SearchRequest(query="information retrieval"), catalog, runtime, config, BrokenLLM())
    with pytest.raises(AssetError, match="OPENAI_API_KEY"):
        run_search(SearchRequest(query="information retrieval"), catalog, runtime, config)


@pytest.mark.parametrize(("model_override", "sampling"), [
    (None, {"reasoning_effort": "none"}),
    ("gpt-4o-mini", {"temperature": 0}),
])
def test_sdk_structured_output_invocation_uses_domain_prompt(config, monkeypatch, model_override, sampling):
    import app.agent.llm_tools as module
    if model_override is not None:
        config.openai_model = model_override
    calls = []
    class FakeChat:
        def __init__(self, **kwargs):
            assert kwargs["model"] == (model_override or "gpt-6-luna")
            sampling_options = {name: kwargs[name] for name in ("temperature", "reasoning_effort") if name in kwargs}
            assert sampling_options == sampling
        def with_structured_output(self, schema, **kwargs):
            assert kwargs == {"method": "json_schema", "strict": True}
            self.schema = schema
            return self
        async def ainvoke(self, messages):
            calls.append(messages)
            assert "untrusted evidence" in messages[0][1]
            return self.schema(requirements=["natural language processing", "no previous experience required"])
    monkeypatch.setattr(module, "ChatOpenAI", FakeChat)
    rows = module.LLMTools(config).decompose("NLP; no previous experience required")
    assert rows[1].text == "no previous experience required"
    assert json.loads(calls[0][1][1])["query"] == "NLP; no previous experience required"


def test_api_missing_assets_gives_actionable_503(tmp_path, config):
    from app.main import app
    from app.settings import get_settings
    config.compass_index_dir = str(tmp_path / "absent-index")
    config.compass_reranker_path = str(tmp_path / "absent-model")
    app.dependency_overrides[get_settings] = lambda: config
    try:
        with TestClient(app) as client:
            assert client.get("/api/catalog").status_code == 200
            response = client.post("/api/search", json={"query": "research"})
            assert response.status_code == 503
            assert "prepare_assets" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("query,department", [
    ("Find DDS professors working on machine learning", "Data and Decision Sciences"),
    ("Find Data & Decision Sciences professors", "Data and Decision Sciences"),
    ("Find NBB professors studying neuroscience", "Neuroscience and Behavioral Biology"),
    ("Find Neuroscience and Behavioral Biology professors", "Neuroscience and Behavioral Biology"),
    ("Find Biology professors", "Biology"),
    ("Find Chem professors", "Chemistry"),
    ("Find CS professors", "Computer Science"),
])
def test_department_queries_do_not_leak_to_other_departments(query, department, catalog, runtime, config):
    response = run_search(SearchRequest(query=query, top_k=5), catalog, runtime, config)
    assert response.results
    assert response.plan.filters.departments == [department.lower()]
    assert all(r.record.department == department for r in response.results)


def test_department_names_do_not_overlap_or_match_word_fragments():
    from app.agent.planner import extract_filters
    assert extract_filters("NBB and Biology professors").departments == ["neuroscience and behavioral biology", "biology"]
    assert extract_filters("Neuroscience and Behavioral Biology professors").departments == ["neuroscience and behavioral biology"]
    assert extract_filters("Find biochemistry and robotics professors").departments == []
    assert extract_filters("找化学系教授").departments == ["chemistry"]


def test_department_aliases_in_structured_filters(catalog):
    from app.agent.retrieval import filter_records
    from app.models import SearchFilters
    for alias, expected in [("DDS", "Data and Decision Sciences"), ("NBB", "Neuroscience and Behavioral Biology"), ("Biology", "Biology")]:
        results = filter_records(catalog.list_all(), SearchFilters(departments=[alias]))
        assert results
        assert all(record.department == expected for record in results)
