# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Offline contract checks; real connectivity is explicitly tested with make check-openai."""
import json

import pytest
from fastapi.testclient import TestClient

from app.agent import llm_tools as module
from app.models import EvidenceMatch


def stub_tool(config, monkeypatch, outputs):
    calls = []

    class FakeChat:
        def __init__(self, **kwargs):
            assert kwargs["timeout"] == config.compass_llm_timeout

        def with_structured_output(self, schema, **kwargs):
            assert kwargs == {"method": "json_schema", "strict": True}
            self.schema = schema
            return self

        async def ainvoke(self, messages):
            calls.append((self.schema, json.loads(messages[1][1])))
            data = outputs.pop(0)
            return self.schema(**data) if data is not None else None

    monkeypatch.setattr(module, "ChatOpenAI", FakeChat)
    return module.LLMTools(config), calls


def evidence_rows():
    return [EvidenceMatch(requirement_label="R1", requirement_text="natural language processing",
                          record_id=f"faculty-{i}", source="summary", source_url="https://example.edu/profile",
                          evidence=f"Research passage {i}", score=1) for i in range(2)]


def test_structured_plan_carries_translated_search_query(config, monkeypatch):
    llm, calls = stub_tool(config, monkeypatch, [{
        "intent": "new_search", "action": "retrieve_new", "reason": "Find NLP faculty",
        "record_types": ["faculty"], "departments": ["Computer Science"], "topics": [],
        "upcoming_only": False, "search_query": "Computer Science professors natural language processing",
    }])
    plan = llm.plan("找研究自然语言处理的计算机教授", [])
    assert "natural language processing" in plan.query_text
    assert plan.filters.departments == ["Computer Science"]
    assert calls[0][1]["query"] == "找研究自然语言处理的计算机教授"


def test_batch_evidence_uses_indices_not_model_order(config, monkeypatch):
    llm, calls = stub_tool(config, monkeypatch, [{"decisions": [
        {"row_index": 1, "status": "unsupported", "reason": "Not established"},
        {"row_index": 0, "status": "supported", "reason": "Explicit evidence"},
    ]}])
    decisions = llm.verify_evidence_batch(evidence_rows())
    assert [d.status for d in decisions] == ["supported", "unsupported"]
    assert len(calls) == 1
    assert [r["record_id"] for r in calls[0][1]["rows"]] == ["faculty-0", "faculty-1"]


@pytest.mark.parametrize("indices", [[0], [0, 0], [0, 2]])
def test_batch_evidence_rejects_missing_duplicate_and_foreign_rows(indices, config, monkeypatch):
    llm, _ = stub_tool(config, monkeypatch, [{"decisions": [
        {"row_index": i, "status": "supported", "reason": "test"} for i in indices
    ]}])
    with pytest.raises(ValueError, match="row indices"):
        llm.verify_evidence_batch(evidence_rows())


def test_refusal_is_not_a_successful_connection(config, monkeypatch):
    llm, _ = stub_tool(config, monkeypatch, [None])
    with pytest.raises(ValueError, match="no valid structured"):
        llm.check_connection()


def test_ai_status_never_exposes_key_or_claims_connectivity(config):
    from app.main import app
    from app.settings import get_settings
    config.compass_llm_mode = "auto"
    config.openai_api_key = "private-test-secret"
    app.dependency_overrides[get_settings] = lambda: config
    try:
        with TestClient(app) as client:
            response = client.get("/api/ai/status")
            assert response.json()["status"] == "configured"
            assert response.json()["key_configured"] is True
            assert config.openai_api_key not in response.text
            config.openai_api_key = ""
            assert client.get("/api/ai/status").json()["status"] == "not_configured"
            config.compass_llm_mode = "off"
            assert client.get("/api/ai/status").json()["status"] == "disabled"
    finally:
        app.dependency_overrides.clear()


def test_invalid_comparison_returns_actionable_400(config, monkeypatch):
    import app.main as module_main
    from app.settings import get_settings
    def reject(*args, **kwargs):
        raise ValueError("Select between two and four results to compare.")
    monkeypatch.setattr(module_main, "run_search", reject)
    module_main.app.dependency_overrides[get_settings] = lambda: config
    try:
        with TestClient(module_main.app) as client:
            result = client.post("/api/search", json={"query": "Compare selected"})
            assert result.status_code == 400
            assert "Select" in result.json()["detail"]
    finally:
        module_main.app.dependency_overrides.clear()
