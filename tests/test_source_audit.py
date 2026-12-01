# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("source_audit", Path(__file__).resolve().parents[1] / "scripts/summarize_source_audit.py")
audit_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_tool)


def fixture():
    raw = json.dumps({"run_id": "example", "cases": [{
        "case": {"id": "S01", "category": "retrieval"}, "calls_attempted": 1,
        "turns": [{"response": {"results": [{"record": {"id": "a"}}]}}],
        "auto": {"hit_at_k": 1},
    }]}).encode()
    audit = {"review_type": "ai_source_audit", "run_id": "example",
             "results_sha256": hashlib.sha256(raw).hexdigest(),
             "sources": {"a": {"access": "direct"}},
             "cases": [{"id": "S01", "records": {"a": "partial"}, "answer_quality": "partial",
                        "hallucination": "unverifiable", "citation_issue": True, "note": "Missing exact source support."}]}
    return raw, audit


def test_hit_does_not_override_partial_relevance_or_unresolved_facts():
    raw, audit = fixture()
    _, summary = audit_tool.validate_and_summarize(raw, audit)
    assert summary["reference_hits"] == 1
    assert summary["retrieval_returned_record_grades"] == {"partial": 1}
    assert summary["hallucination_assessments"] == {"unverifiable": 1}


def test_stale_results_cannot_reuse_audit():
    raw, audit = fixture()
    with pytest.raises(ValueError, match="exact results"):
        audit_tool.validate_and_summarize(raw + b"\n", audit)


def test_missing_record_review_is_rejected():
    raw, audit = fixture()
    audit["cases"][0]["records"] = {}
    with pytest.raises(ValueError, match="every returned record"):
        audit_tool.validate_and_summarize(raw, audit)


def test_duplicate_case_review_is_rejected():
    raw, audit = fixture()
    audit["cases"].append(audit["cases"][0])
    with pytest.raises(ValueError, match="exactly once"):
        audit_tool.validate_and_summarize(raw, audit)


def test_expanded_suite_keeps_original_cases_and_valid_references():
    root = Path(__file__).resolve().parents[1]
    original = json.loads((root / "evaluation/cases.json").read_text())
    expanded = json.loads((root / "evaluation/cases-expanded.json").read_text())
    assert expanded["cases"][:12] == original["cases"]
    assert len(expanded["cases"]) == 24
    assert sum(1 + len(c.get("setup_queries", [])) for c in expanded["cases"]) == 30
    ids = {r["id"] for r in json.loads((root / "backend/data/seed_catalog.json").read_text())}
    assert all(set(c.get("gold_ids", [])) <= ids for c in expanded["cases"])
