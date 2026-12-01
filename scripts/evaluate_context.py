# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Frozen multi-turn regression cases; routing checks are not semantic review."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_IDS = {"S09", "S10", "S11", "S12", "S19", "S20"}
HCI = "Find CS faculty researching human-computer interaction and accessibility."
KWON = "Find CS faculty studying human digitization and telepresence."


def read(path):
    return json.loads(Path(path).read_text())


def write_new(path, data):
    with Path(path).open("x") as stream:
        stream.write(json.dumps(data, indent=2) + "\n")


def make_suite(destination):
    original = read(ROOT / "evaluation/cases-expanded-at3.json")
    cases = [c for c in original["cases"] if c["id"] in ORIGINAL_IDS]
    additions = [
        ("C01", [HCI], "Compare the first and third results and give their official source links.",
         "compare_previous_results", "rerank_existing", "Compare exactly positions 1 and 3 in prior displayed order, not positions 1 and 2."),
        ("C02", [HCI], "Which of those is the fifth result? Give me its lab website.",
         "follow_up_on_previous_results", "rerank_existing", "No fifth result exists at top_k=3: return no substitute or invented link."),
        ("C03", [KWON], "Find upcoming career events.",
         "new_search", "retrieve_new", "Use a fresh career-event search, not the faculty working set; return only eligible future career events, or honestly report no catalog match."),
        ("C04", [HCI, "Only show those focused on accessibility."],
         "Which of those has a lab website? Give me the source link.",
         "follow_up_on_previous_results", "rerank_existing", "Use only the immediately preceding filtered set and return its lab links or explicitly disclose missing lab URLs."),
        ("C05", [KWON], "Give me their lab websites.",
         "follow_up_on_previous_results", "rerank_existing", "Resolve 'their' to the previous faculty, without starting an unrelated search."),
        ("C06", [HCI], "Compare the second and third results and give their official source links.",
         "compare_previous_results", "rerank_existing", "Compare exactly prior positions 2 and 3, preserving their order."),
    ]
    for cid, setup, query, intent, action, focus in additions:
        case = dict(id=cid, category="context", setup_queries=setup, query=query,
                    expected_intent=intent, expected_action=action,
                    expected_nonempty=cid not in {"C02", "C03"}, review_focus=focus)
        if cid == "C02":
            case["expected_empty"] = True
        cases.append(case)
    write_new(destination, {**original, "name": "Context regression: 6 unchanged + 6 supplementary scenarios",
                            "notes": "Separate context evaluation, not retrieval metrics. Supplementary cases specified before execution. Semantic answer review is separate from routing checks.",
                            "cases": cases})


def evaluate(results):
    reviews = []
    position_cases = {"S09": [0, 1], "C01": [0, 2], "C06": [1, 2]}
    link_cases = {"S11", "S20", "C04", "C05"}
    for row in results["cases"]:
        cid = row["case"]["id"]
        checks = {}
        if row.get("error") or len(row["turns"]) < 2:
            reviews.append({"case_id": cid, "structural_pass": False, "error": row.get("error"),
                            "semantic_review": None})
            continue
        prior = [r["record"] for r in row["turns"][-2]["response"]["results"]]
        response = row["turns"][-1]["response"]
        records = [r["record"] for r in response["results"]]
        ids = [r["id"] for r in records]
        answer = response["answer"]
        checks["routing_and_boundary"] = row["auto"]["context_routing_pass"]
        if cid in position_cases:
            positions = position_cases[cid]
            checks["enough_setup_results"] = len(prior) > max(positions)
            expected = [prior[i] for i in positions if i < len(prior)]
            checks["exact_referents_and_order"] = ids == [r["id"] for r in expected]
            checks["names_and_sources"] = all(r["title"] in answer and r["source_url"] in answer for r in expected)
            checks["comparison_not_just_listing"] = "Difference in the supplied descriptions" in answer or "Shared catalog research tags" in answer
        elif cid in link_cases:
            checks["exact_previous_set"] = ids == [r["id"] for r in prior]
            checks["correct_links_or_missing_disclosure"] = all(
                r["title"] in answer and (
                    r["lab_url"] in answer and r["source_url"] in answer if r.get("lab_url")
                    else "no lab website URL is available" in answer
                ) for r in prior)
        elif cid == "S10":
            checks["accessibility_filter"] = ids == ["faculty-kristin-williams"]
            checks["answer_matches_filter"] = "Kristin Williams" in answer and "accessibility" in answer.lower()
        elif cid in {"S19", "C02"}:
            checks["no_substituted_results"] = not ids
            checks["explicit_no_match"] = "No matching catalog records" in answer
        elif cid == "S12":
            checks["new_department"] = bool(records) and all(r["department"] == "Biology" for r in records)
            checks["target_answer"] = "Jaap de Roode" in answer
        elif cid == "C03":
            from datetime import datetime
            now = datetime.fromisoformat(results["suite"]["as_of"])
            checks["career_event_filter"] = response["plan"]["filters"]["record_types"] == ["career_event"] and response["plan"]["filters"]["upcoming_only"]
            checks["future_events_only"] = all(r["record_type"] == "career_event" and
                r.get("event_end", r.get("event_start")) and
                datetime.fromisoformat(r.get("event_end") or r["event_start"]) >= now for r in records)
            checks["answer_or_explicit_no_match"] = all(r["title"] in answer for r in records) if records else "No matching catalog records" in answer
        else:
            raise ValueError(f"Missing checks for {cid}")
        reviews.append({"case_id": cid, "cohort": "original" if cid in ORIGINAL_IDS else "supplementary",
                        "checks": checks, "structural_pass": all(checks.values()),
                        "semantic_review": None,
                        "warning": "Text and identity checks are not independent factual verification; inspect the actual answer and sources."})
    return {"run_id": results["run_id"], "llm_mode": results["metadata"]["llm_mode"], "reviews": reviews}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["suite", "score"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    if args.command == "suite":
        make_suite(args.output)
    else:
        write_new(args.output, evaluate(read(args.results)))
