# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import copy

import pytest

from test_retrieval_metrics import fixture, module


def variant():
    results, gold = fixture()
    reference = copy.deepcopy(results["suite"])
    results["suite"]["top_k"] = 3
    results["metadata"]["suite_sha256"] = "new-cutoff-config"
    return results, gold, reference


def test_at3_preserves_full_gold_and_ignores_fourth_result():
    assert module.metrics(["a", "x", "b", "c"], ["a", "b", "c", "d"], k=3) == {
        "hit_at_1": 1, "hit_at_3": 1, "recall_at_3": .5, "precision_at_3": 2 / 3}


def test_at3_fixed_denominator_with_fewer_results():
    assert module.metrics(["a"], ["a"], k=3)["precision_at_3"] == 1 / 3
    assert module.metrics(["a", "a", "a", "b"], ["a", "b"], k=3)["recall_at_3"] == .5


def test_cutoff_only_variant_uses_unchanged_gold():
    r, g, reference = variant()
    before = copy.deepcopy(g)
    summary = module.evaluate(r, g, reference, "s")
    scores = summary["groups"]["retrieval"]
    assert scores["recall_at_3"] == .5
    assert scores["precision_at_3"] == 1 / 3
    assert g == before
    assert summary["top_k"] == 3
    report = module.report(summary)
    assert "Hit@3 | Recall@3 | Precision@3" in report
    assert "Hit@5" not in report


@pytest.mark.parametrize("change", ["query", "cases", "as_of"])
def test_reference_does_not_allow_changes_beyond_cutoff(change):
    r, g, reference = variant()
    if change == "query":
        r["suite"]["cases"][0]["query"] = "different question"
    elif change == "cases":
        r["suite"]["cases"] = []
    else:
        r["suite"]["as_of"] = "different time"
    with pytest.raises(ValueError, match="cutoff-only"):
        module.evaluate(r, g, reference, "s")


def test_cutoff_variant_requires_verified_reference_hash():
    r, g, reference = variant()
    with pytest.raises(ValueError, match="cutoff-only"):
        module.evaluate(r, g, reference, "incorrect")
    with pytest.raises(ValueError, match="cutoff-only"):
        module.evaluate(r, g)


@pytest.mark.parametrize("k", [0, 1, -3, 21, 3.5, True])
def test_invalid_cutoff_rejected(k):
    with pytest.raises(ValueError):
        module.metrics(["a"], ["a"], k=k)
