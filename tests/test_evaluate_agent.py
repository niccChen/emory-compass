# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("evaluate_agent", Path(__file__).resolve().parents[1] / "scripts/evaluate_agent.py")
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)


def turn(ids, action="retrieve_new", intent="new_search", recall="faiss"):
    return {"response": {"results": [{"record": {"id": item}} for item in ids],
                         "plan": {"action": action, "intent": intent},
                         "trace": [{"stage": "recall", "mode": recall}],
                         "verification": {"status": "supported"}}}


def row(case, turns, error=None):
    return {"case": case, "turns": turns, "error": error, "calls_attempted": len(turns) + bool(error),
            "auto": evaluation.auto_scores(case, turns, error)}


def results():
    return {"run_id": "test", "cases": [
        row({"id": "R1", "category": "retrieval", "gold_ids": ["a", "b"]}, [turn(["a"])]),
        row({"id": "R2", "category": "retrieval", "gold_ids": ["c"]}, [], "failed"),
        row({"id": "G1", "category": "guardrail"}, [turn([])]),
    ]}


def test_hit_is_not_recall_and_failure_stays_in_denominator():
    summary = evaluation.summarize(results())
    assert summary["retrieval_cases"] == 2
    assert summary["hit_at_k"] == 0.5
    assert summary["reference_recall_at_k"] == 0.25
    assert summary["completed"] == 2


def test_pending_review_does_not_mean_zero_hallucinations():
    data = results()
    summary = evaluation.summarize(data, evaluation.review_template(data))
    assert summary["reviewed_answers"] == 0
    assert summary["verification_correct"] == 0


def test_empty_failure_cannot_pass_empty_check():
    case = {"category": "guardrail", "expected_empty": True}
    assert evaluation.auto_scores(case, [turn([])])["empty_result_check"] is True
    assert evaluation.auto_scores(case, [], "failed")["empty_result_check"] is False


def test_context_empty_or_leaking_result_fails():
    case = {"category": "context", "expected_intent": "aspect_filter",
            "expected_action": "rerank_existing", "expected_nonempty": True}
    def score(ids):
        return evaluation.auto_scores(case, [turn(["a"]), turn(ids, "rerank_existing", "aspect_filter", "working_set")])
    assert score(["a"])["context_routing_pass"] is True
    assert score([])["context_routing_pass"] is False
    assert score(["b"])["context_routing_pass"] is False


def test_context_topic_switch_needs_fresh_retrieval_and_new_target():
    case = {"category": "context", "expected_intent": "new_search", "expected_action": "retrieve_new",
            "expected_nonempty": True, "gold_ids": ["b"]}
    assert evaluation.auto_scores(case, [turn(["a"]), turn(["b"])])["context_routing_pass"] is True
    assert evaluation.auto_scores(case, [turn(["a"]), turn(["a"])])["context_routing_pass"] is False


def test_manual_review_controls_verification_and_hallucination_metrics():
    data = results()
    reviews = evaluation.review_template(data)
    reviews["reviews"][0].update(reviewed=True, reviewer="Reviewer", expected_verification="unsupported",
                                hallucination_present=True, evidence_notes="Sentence not supported by record a.")
    summary = evaluation.summarize(data, reviews)
    assert summary["reviewed_answers"] == 1
    assert summary["verification_correct"] == 0
    assert summary["hallucinated_answers"] == 1


def test_review_must_match_run_and_have_evidence():
    data = results()
    reviews = evaluation.review_template(data)
    reviews["run_id"] = "other"
    with pytest.raises(ValueError, match="different run"):
        evaluation.summarize(data, reviews)
    reviews["run_id"] = "test"
    reviews["reviews"][0]["reviewed"] = True
    with pytest.raises(ValueError, match="Incomplete"):
        evaluation.summarize(data, reviews)


def test_duplicate_review_rejected():
    data = results()
    reviews = evaluation.review_template(data)
    reviews["reviews"].append(reviews["reviews"][0])
    with pytest.raises(ValueError, match="Duplicate"):
        evaluation.summarize(data, reviews)


def test_empty_retrieval_population_is_not_zero():
    summary = evaluation.summarize({"cases": []})
    assert summary["hit_at_k"] is None
    assert summary["reference_recall_at_k"] is None


def test_suite_references_exist_in_real_catalog():
    root = Path(__file__).resolve().parents[1]
    suite = evaluation.read_json(root / "evaluation/cases.json")
    catalog = evaluation.read_json(root / "backend/data/seed_catalog.json")
    evaluation.validate_suite(suite, {record["id"] for record in catalog})
    assert len(suite["cases"]) == 12
    assert sum(1 + len(case.get("setup_queries", [])) for case in suite["cases"]) == 16
