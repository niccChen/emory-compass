# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import copy
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("retrieval_eval", Path(__file__).resolve().parents[1] / "scripts/evaluate_retrieval.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture():
    case = {"id": "S01", "category": "retrieval", "query": "unchanged"}
    results = {"run_id": "test", "metadata": {"catalog_sha256": "c", "suite_sha256": "s"},
               "suite": {"top_k": 5, "cases": [case]},
               "cases": [{"case": case, "turns": [{"response": {"results": [{"record": {"id": "a"}}]}}], "error": None}]}
    gold = {"version": "v", "reviewer": "test", "catalog_sha256": "c", "suite_sha256": "s", "top_k": 5,
            "records": {"a": {}, "b": {}},
            "cases": [{"id": "S01", "query": "unchanged", "gold_ids": ["a", "b"],
                       "rule": "static", "complete_within_reviewed_sources": True,
                       "judgments": {"a": "relevant", "b": "relevant"}}]}
    return results, gold


def test_multiple_gold_and_fixed_denominator():
    assert module.metrics(["x", "a"], ["a", "b"]) == {
        "hit_at_1": 0, "hit_at_5": 1, "recall_at_5": .5, "precision_at_5": .2}


def test_duplicates_consume_slots_and_never_inflate_credit():
    assert module.metrics(["a"] * 5 + ["b"], ["a", "b"])["recall_at_5"] == .5


def test_no_results_is_zero_not_excluded():
    assert all(v == 0 for v in module.metrics([], ["a"]).values())


def test_empty_gold_requires_separate_handling():
    with pytest.raises(ValueError):
        module.metrics([], [])


def test_failed_search_counts_as_zero():
    r, g = fixture()
    r["cases"][0]["error"] = "failed"
    result = module.evaluate(r, g)
    assert result["groups"]["retrieval"]["scored_cases"] == 1
    assert result["groups"]["retrieval"]["hit_at_5"] == 0


def test_macro_recall_not_pooled_recall():
    r, g = fixture()
    case = {"id": "S02", "category": "retrieval", "query": "second"}
    r["suite"]["cases"].append(case)
    row = copy.deepcopy(r["cases"][0]); row["case"] = case
    r["cases"].append(row)
    q = copy.deepcopy(g["cases"][0]); q.update(id="S02", query="second", gold_ids=["a"])
    q["judgments"]["b"] = "no_documented_full_match"
    g["cases"].append(q)
    assert module.evaluate(r, g)["groups"]["retrieval"]["recall_at_5"] == .75


@pytest.mark.parametrize("key", ["catalog_sha256", "suite_sha256"])
def test_hash_mismatch_rejected(key):
    r, g = fixture(); g[key] = "changed"
    with pytest.raises(ValueError):
        module.evaluate(r, g)


def test_missing_case_rejected():
    r, g = fixture(); r["cases"] = []
    with pytest.raises(ValueError):
        module.evaluate(r, g)


def test_missing_candidate_judgment_rejected():
    r, g = fixture(); del g["cases"][0]["judgments"]["b"]
    with pytest.raises(ValueError):
        module.evaluate(r, g)


def test_unresolved_not_counted_as_zero_or_success():
    r, g = fixture(); g["cases"][0]["complete_within_reviewed_sources"] = False
    s = module.evaluate(r, g)
    assert s["unresolved_cases"] == ["S01"]
    assert s["groups"]["retrieval"]["scored_cases"] == 0
    assert s["groups"]["retrieval"]["recall_at_5"] is None


def test_gold_disagreement_rejected():
    r, g = fixture(); g["cases"][0]["gold_ids"] = ["a"]
    with pytest.raises(ValueError):
        module.evaluate(r, g)


def test_context_gold_uses_setup_not_final_results():
    r, g = fixture(); c = r["suite"]["cases"][0]
    c.update(category="context", setup_queries=["setup"])
    r["cases"][0]["turns"].insert(0, {"response": {"results": [{"record": {"id": i}} for i in ["b", "a"]]}})
    g["cases"][0]["rule"] = "previous_first_two"
    s = module.evaluate(r, g)
    assert s["cases"][0]["gold_ids"] == ["a", "b"]
    assert s["groups"]["context"]["recall_at_5"] == .5


def test_empty_gold_failure_is_not_correct_abstention():
    r, g = fixture(); g["cases"][0]["gold_ids"] = []
    g["cases"][0]["judgments"] = {i: "no_documented_full_match" for i in ["a", "b"]}
    r["cases"][0]["error"] = "failed"
    assert module.evaluate(r, g)["empty_gold"] == {"cases": 1, "correct_empty_returns": 0}
