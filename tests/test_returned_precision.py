# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import copy

import pytest

from test_retrieval_metrics import fixture, module


@pytest.mark.parametrize("ranked,gold,expected", [
    (["a"], ["a"], 1),
    (["a", "x"], ["a"], .5),
    (["a", "x", "b", "c"], ["a", "b", "c"], 2 / 3),
    ([], ["a"], 0),
    (["a", "a"], ["a"], .5),
])
def test_actual_returned_denominator(ranked, gold, expected):
    scores = module.metrics(ranked, gold, k=3, precision_denominator="returned")
    assert scores["precision_at_3"] == expected
    fixed = module.metrics(ranked, gold, k=3)
    for name in ("hit_at_1", "hit_at_3", "recall_at_3"):
        assert scores[name] == fixed[name]


def test_returned_precision_is_macro_not_pooled():
    r, g = fixture()
    case = {"id": "S02", "category": "retrieval", "query": "second"}
    r["suite"]["cases"].append(case)
    row = copy.deepcopy(r["cases"][0])
    row["case"] = case
    row["turns"][0]["response"]["results"] = [{"record": {"id": i}} for i in ["a", "b"]]
    r["cases"].append(row)
    q = copy.deepcopy(g["cases"][0])
    q.update(id="S02", query="second", gold_ids=["a"])
    q["judgments"]["b"] = "no_documented_full_match"
    g["cases"].append(q)
    summary = module.evaluate(r, g, precision_denominator="returned")
    assert summary["groups"]["retrieval"]["precision_at_5"] == .75
    assert summary["precision_denominator"] == "returned"
    assert "not the fixed-denominator" in module.report(summary)


def test_invalid_denominator_rejected():
    with pytest.raises(ValueError, match="denominator"):
        module.metrics(["a"], ["a"], k=3, precision_denominator="unknown")
