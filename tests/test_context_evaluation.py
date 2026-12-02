# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("context_eval", ROOT / "scripts/evaluate_context.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
ORIGINAL_IDS, evaluate, make_suite = module.ORIGINAL_IDS, module.evaluate, module.make_suite


def original_results():
    data = json.loads((ROOT / "tests/fixtures/context-original-results.json").read_text())
    data["cases"] = [c for c in data["cases"] if c["case"]["id"] in ORIGINAL_IDS]
    return data


def test_original_scenarios_unchanged(tmp_path):
    path = tmp_path / "suite.json"
    make_suite(path)
    old = json.loads((ROOT / "evaluation/cases-expanded-at3.json").read_text())
    new = json.loads(path.read_text())
    assert [c for c in new["cases"] if c["id"] in ORIGINAL_IDS] == [
        c for c in old["cases"] if c["id"] in ORIGINAL_IDS]
    assert len(new["cases"]) == 12


def test_review_remains_pending_despite_routing_pass():
    assert all(r["semantic_review"] is None for r in evaluate(original_results())["reviews"])


def test_wrong_comparison_order_fails():
    data = original_results()
    row = next(c for c in data["cases"] if c["case"]["id"] == "S09")
    row["turns"][-1]["response"]["results"].reverse()
    review = next(r for r in evaluate(data)["reviews"] if r["case_id"] == "S09")
    assert not review["checks"]["exact_referents_and_order"]
    assert not review["structural_pass"]


def test_wrong_lab_link_fails_even_with_correct_routing():
    data = original_results()
    row = next(c for c in data["cases"] if c["case"]["id"] == "S11")
    row["turns"][-1]["response"]["answer"] = "Youngjoong Kwon: https://example.org/fake-lab"
    review = next(r for r in evaluate(data)["reviews"] if r["case_id"] == "S11")
    assert review["checks"]["routing_and_boundary"]
    assert not review["structural_pass"]


def test_unfiltered_extra_record_fails():
    data = original_results()
    row = next(c for c in data["cases"] if c["case"]["id"] == "S10")
    row["turns"][-1]["response"]["results"].append(copy.deepcopy(row["turns"][-2]["response"]["results"][1]))
    review = next(r for r in evaluate(data)["reviews"] if r["case_id"] == "S10")
    assert not review["checks"]["accessibility_filter"]
