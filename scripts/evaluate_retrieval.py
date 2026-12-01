# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Score frozen agent retrievals with versioned website-reviewed relevance labels."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

def metric_names(k):
    return ("hit_at_1", f"hit_at_{k}", f"recall_at_{k}", f"precision_at_{k}")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def metrics(ranked, gold, k=5, precision_denominator="fixed"):
    if type(k) is not int or not 2 <= k <= 20:
        raise ValueError("Metric cutoff must be an integer from 2 to 20")
    if precision_denominator not in {"fixed", "returned"}:
        raise ValueError("Precision denominator must be fixed or returned")
    gold = set(gold)
    if not gold:
        raise ValueError("Empty gold must be reported separately")
    # Duplicate IDs consume rank slots, but cannot earn relevance credit twice.
    hits = len(set(ranked[:k]) & gold)
    denominator = k if precision_denominator == "fixed" else len(ranked[:k])
    return {"hit_at_1": int(bool(ranked) and ranked[0] in gold),
            f"hit_at_{k}": int(hits > 0), f"recall_at_{k}": hits / len(gold),
            f"precision_at_{k}": hits / denominator if denominator else 0.0}


def result_ids(turn):
    return [x["record"]["id"] for x in turn["response"]["results"]]


def evaluate(results, gold, reference_suite=None, reference_suite_sha256=None, precision_denominator="fixed"):
    if precision_denominator not in {"fixed", "returned"}:
        raise ValueError("Precision denominator must be fixed or returned")
    if results["metadata"]["catalog_sha256"] != gold["catalog_sha256"]:
        raise ValueError("Frozen catalog_sha256 mismatch")
    k = results["suite"]["top_k"]
    if type(k) is not int or not 2 <= k <= 20:
        raise ValueError("Metric cutoff must be an integer from 2 to 20")
    if results["metadata"]["suite_sha256"] != gold["suite_sha256"]:
        # A new cutoff is a separate run configuration, not a new question set.
        # Require the original hash-verified suite and permit only top_k to differ.
        if (reference_suite is None or reference_suite_sha256 != gold["suite_sha256"]
                or {**reference_suite, "top_k": k} != results["suite"]):
            raise ValueError("Frozen suite_sha256 mismatch: only a verified cutoff-only variant is allowed")
    elif k != gold["top_k"]:
        raise ValueError("Cutoff changed without a versioned suite configuration")
    names = metric_names(k)
    expected = {c["id"]: c for c in results["suite"]["cases"]}
    rows = {r["case"]["id"]: r for r in results["cases"]}
    labels = {r["id"]: r for r in gold["cases"]}
    if (len(rows) != len(results["cases"]) or len(labels) != len(gold["cases"])
            or set(rows) != set(expected) or set(labels) != set(expected)):
        raise ValueError("Missing, duplicate or extra cases")
    all_ids = set(gold["records"])
    scores = []
    for cid, case in expected.items():
        row, qrel = rows[cid], labels[cid]
        if qrel["query"] != case["query"] or row["case"] != case:
            raise ValueError(f"Changed test case: {cid}")
        if set(qrel["judgments"]) != all_ids or not set(qrel["gold_ids"]) <= all_ids:
            raise ValueError(f"Incomplete candidate judgments: {cid}")
        if set(qrel["gold_ids"]) != {rid for rid, status in qrel["judgments"].items() if status == "relevant"}:
            raise ValueError(f"Gold/judgment disagreement: {cid}")
        turns = row["turns"]
        failed = bool(row.get("error")) or len(turns) != len(case.get("setup_queries", [])) + 1
        ranked = result_ids(turns[-1]) if turns and not failed else []
        previous = result_ids(turns[-2]) if len(turns) > 1 else []
        if not set(ranked + previous) <= all_ids:
            raise ValueError(f"Unknown returned record ID: {cid}")
        target = set(qrel["gold_ids"])
        complete = qrel["complete_within_reviewed_sources"]
        reason = ""
        if qrel["rule"] == "previous_first_two":
            target = set(previous[:2])
            complete = len(previous) >= 2
            reason = "Selection from actual setup ranking, not topic relevance."
        elif qrel["rule"] == "previous_intersection":
            target &= set(previous)
            unresolved = [rid for rid in previous if qrel["judgments"][rid] == "unknown"]
            complete = bool(previous) and not unresolved
            reason = "Gold intersected with actual setup working set."
            if unresolved:
                reason += " Unreviewed candidates: " + ", ".join(unresolved)
        if cid == "S08":
            reason = "Current recruiting/no-experience eligibility has not been established."
        item = {"id": cid, "category": case["category"], "query": case["query"],
                "gold_ids": sorted(target), "ranked_ids": ranked[:k], "failed": failed,
                "complete": complete, "reason": reason, "metrics": None,
                "empty_return_correct": None, "missing_gold_ids": sorted(target - set(ranked[:k])),
                "nonrelevant_returned_ids": sorted(set(ranked[:k]) - target)}
        if complete and target:
            item["metrics"] = metrics(ranked, target, k, precision_denominator)
        elif complete:
            item["empty_return_correct"] = not failed and not ranked
        scores.append(item)
    groups = {}
    for category in ("retrieval", "context"):
        selected = [r for r in scores if r["category"] == category and r["metrics"] is not None]
        groups[category] = {"scored_cases": len(selected),
                            "total_cases": sum(r["category"] == category for r in scores),
                            **{m: sum(r["metrics"][m] for r in selected) / len(selected) if selected else None for m in names}}
    negatives = [r for r in scores if r["empty_return_correct"] is not None]
    return {"run_id": results["run_id"], "gold_version": gold["version"], "top_k": k,
            "precision_denominator": precision_denominator,
            "reviewer": gold["reviewer"], "groups": groups,
            "empty_gold": {"cases": len(negatives), "correct_empty_returns": sum(r["empty_return_correct"] for r in negatives)},
            "unresolved_cases": [r["id"] for r in scores if not r["complete"]],
            "failures": [r["id"] for r in scores if r["failed"]], "cases": scores}


def report(summary):
    k = summary.get("top_k", 5)
    names = metric_names(k)
    if summary.get("precision_denominator", "fixed") == "returned":
        precision_note = (f"Precision@{k} uses this project's returned-count convention: for each query, "
                          f"divide relevant unique IDs in the first {k} returned positions by the actual number "
                          f"returned in those positions (at most {k}), then macro-average across queries. "
                          f"Empty returns with nonempty gold score zero. This is not the fixed-denominator "
                          f"Precision@{k} used in earlier reports; higher values after this definition change "
                          "do not establish an agent improvement.")
    else:
        precision_note = f"Precision@{k} always divides by {k}; absent slots count as nonrelevant."
    lines = ["# Website-Reviewed Retrieval Evaluation", "",
             f"Run: `{summary['run_id']}`. Gold: `{summary['gold_version']}`.", "",
             "AI-reviewed development evaluation, not independent human annotation or a held-out benchmark.",
             "Completeness is relative to the frozen catalog and enumerated primary-source evidence pool, not the entire web.",
             "No answer-generation, hallucination, or verification score is reported.", "",
             f"| Group | Scored / total | Hit@1 | Hit@{k} | Recall@{k} | Precision@{k} |",
             "| --- | --- | --- | --- | --- | --- |"]
    for name, g in summary["groups"].items():
        vals = [f"{100*g[m]:.2f}%" if g[m] is not None else "N/A" for m in names]
        lines.append(f"| {name} | {g['scored_cases']}/{g['total_cases']} | " + " | ".join(vals) + " |")
    n = summary["empty_gold"]
    lines += ["", "Main comparison uses the retrieval group only. Context is separate: S09 evaluates selection of previous results, not research relevance.",
              precision_note,
              f"Recall@{k} is macro-averaged over full nonempty complete gold sets, never truncated to the cutoff. Failed searches with known nonempty gold score zero.",
              f"All turns, including context setup turns, were requested with top_k={k}. Changing this cutoff also changes the agent's coarse recall budget and potentially its working set; this is a separate run, not a relabeling of old scores.",
              f"Known-empty scoped cases: {n['correct_empty_returns']}/{n['cases']} correct empty returns. These do not enter the four-metric macro averages.",
              "Unresolved cases (not silently counted as correct): " + ", ".join(summary["unresolved_cases"] or ["none"]) + ".", "",
              "## Per-Question Results", "", f"| ID | Gold size | Hit@1 | Hit@{k} | Recall@{k} | Precision@{k} | Missing relevant IDs |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in summary["cases"]:
        vals = [f"{r['metrics'][m]:.4f}" for m in names] if r["metrics"] else ["N/A"] * 4
        lines.append(f"| {r['id']} | {len(r['gold_ids'])} | " + " | ".join(vals) + " | " + ", ".join(r["missing_gold_ids"]) + " |")
    lines += ["", "Full ranked IDs, nonrelevant returned IDs, dynamic-context gold and unresolved reasons are in the companion JSON.",
              "Original test cases and legacy runner outputs remain untouched; this report supersedes neither their labels nor their historical numbers."]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_dir", type=Path)
    p.add_argument("gold", type=Path)
    p.add_argument("--reference-suite", type=Path, help="Original gold-bound suite; permits a new run differing only in top_k")
    p.add_argument("--precision-denominator", choices=("fixed", "returned"), default="fixed",
                   help="Use returned for the current project convention; fixed reproduces historical standard scores")
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    results_path = a.run_dir / "results.json"
    results = json.loads(results_path.read_text())
    gold = json.loads(a.gold.read_text())
    if digest(a.run_dir / "catalog.json") != gold["catalog_sha256"]:
        raise ValueError("Run catalog was modified")
    if json.loads((a.run_dir / "suite.json").read_text()) != results["suite"]:
        raise ValueError("Run suite was modified")
    reference_suite = json.loads(a.reference_suite.read_text()) if a.reference_suite else None
    reference_digest = digest(a.reference_suite) if a.reference_suite else None
    summary = evaluate(results, gold, reference_suite, reference_digest, a.precision_denominator)
    summary["provenance"] = {"results_sha256": digest(results_path), "gold_sha256": digest(a.gold),
                             "scorer_sha256": digest(__file__)}
    if a.reference_suite:
        summary["provenance"]["reference_suite_sha256"] = reference_digest
    a.output.mkdir(parents=True, exist_ok=False)
    (a.output / "retrieval-results.json").write_text(json.dumps(summary, indent=2) + "\n")
    (a.output / "retrieval-report.md").write_text(report(summary))
    print(json.dumps({k: v for k, v in summary.items() if k != "cases"}, indent=2))


if __name__ == "__main__":
    main()
