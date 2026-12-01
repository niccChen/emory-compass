# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Summarize an explicitly AI-authored source audit, never human annotations."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def validate_and_summarize(raw_results, audit):
    results = json.loads(raw_results)
    if audit.get("review_type") != "ai_source_audit":
        raise ValueError("Expected an explicitly labeled AI source audit")
    if audit.get("run_id") != results["run_id"] or audit.get("results_sha256") != hashlib.sha256(raw_results).hexdigest():
        raise ValueError("Audit does not match the exact results file")
    rows = {row["case"]["id"]: row for row in results["cases"]}
    reviews = {row["id"]: row for row in audit["cases"]}
    if len(rows) != len(results["cases"]) or len(reviews) != len(audit["cases"]) or rows.keys() != reviews.keys():
        raise ValueError("Audit must cover every scenario exactly once")
    grades, quality, hallucinations = Counter(), Counter(), Counter()
    for cid, row in rows.items():
        review = reviews[cid]
        if row.get("error") or not row["turns"]:
            raise ValueError("Failed calls cannot be source-reviewed as completed answers")
        returned = {item["record"]["id"] for item in row["turns"][-1]["response"]["results"]}
        if returned != review["records"].keys() or not returned <= audit["sources"].keys():
            raise ValueError("Audit must cover every returned record with a source")
        if not set(review["records"].values()) <= {"full", "partial", "unrelated", "unverifiable"}:
            raise ValueError("Invalid relevance grade")
        if review["answer_quality"] not in {"complete", "partial", "failed", "abstained"}:
            raise ValueError("Invalid answer quality")
        if review["hallucination"] not in {"observed", "not_observed", "unverifiable"}:
            raise ValueError("Invalid hallucination assessment")
        if not review.get("note") or not isinstance(review.get("citation_issue"), bool):
            raise ValueError("Each assessment needs evidence notes and a citation judgment")
        if row["case"]["category"] == "retrieval":
            grades.update(review["records"].values())
        quality[review["answer_quality"]] += 1
        hallucinations[review["hallucination"]] += 1
    retrieval = [r for r in rows.values() if r["case"]["category"] == "retrieval"]
    context = [r for r in rows.values() if r["case"]["category"] == "context"]
    empty = [r for r in rows.values() if "expected_empty" in r["case"]]
    return results, {
        "review_type": "ai_source_audit", "scenarios": len(rows),
        "calls_attempted": sum(r["calls_attempted"] for r in rows.values()),
        "retrieval_cases": len(retrieval),
        "reference_hits": sum(r["auto"]["hit_at_k"] for r in retrieval),
        "context_cases": len(context),
        "context_routing_passes": sum(r["auto"]["context_routing_pass"] for r in context),
        "empty_checks": len(empty),
        "empty_checks_passed": sum(r["auto"]["empty_result_check"] for r in empty),
        "retrieval_returned_record_grades": dict(grades),
        "answer_quality": dict(quality), "hallucination_assessments": dict(hallucinations),
        "citation_issue_answers": sum(r["citation_issue"] for r in reviews.values()),
        "source_records": len(audit["sources"]),
        "source_access": dict(Counter(s["access"] for s in audit["sources"].values())),
    }


def render(results, audit, summary):
    grades = summary["retrieval_returned_record_grades"]
    total = sum(grades.values())
    hallucinations = summary["hallucination_assessments"]
    assessed = hallucinations.get("observed", 0) + hallucinations.get("not_observed", 0)
    lines = ["# Expanded Evaluation and AI Source Audit", "",
             f"Run: `{results['run_id']}`. Reviewed: {audit['reviewed_at']}. Reviewer: {audit['reviewer']}.", "",
             audit["scope"], "",
             f"Mode: **{results['metadata']['llm_mode']}**; this run uses real embeddings, FAISS and the learned reranker, but heuristic planning/synthesis/verification. It is not an LLM answer evaluation.", "",
             "## Automatic Regression Checks", "",
             "| Check | Result |", "| --- | --- |",
             f"| Scored scenarios / agent calls | {summary['scenarios']} / {summary['calls_attempted']} |",
             f"| Selected-reference Hit@5 | {summary['reference_hits']} / {summary['retrieval_cases']} |",
             f"| Context routing and working-set checks | {summary['context_routing_passes']} / {summary['context_cases']} |",
             f"| Explicit empty-result checks | {summary['empty_checks_passed']} / {summary['empty_checks']} |", "",
             "These are implementation/reference-hit checks, not exhaustive recall or semantic answer accuracy. The original 12 scenarios remain unchanged in the expanded suite.", "",
             "## Source-Backed Judgments (AI, Not Human)", "",
             f"Across {total} returned record slots in the {summary['retrieval_cases']} fresh searches: " + ", ".join(f"{grade}: {grades.get(grade, 0)}" for grade in ("full", "partial", "unrelated", "unverifiable")) + ". Repeated records across queries count separately. This is not fixed-denominator Precision@5 and not an exhaustive catalog relevance audit.", "",
             "Answer quality across all scenarios: " + ", ".join(f"{key}: {value}" for key, value in summary["answer_quality"].items()) + ". Abstentions are reported separately, not counted as complete answers.", "",
             f"Observed fabricated/contradicted answers: {hallucinations.get('observed', 0)} / {assessed} assessable answers; {hallucinations.get('unverifiable', 0)} unresolved. Do not present this as 0/{summary['scenarios']} hallucinations. Citation/provenance issues: {summary['citation_issue_answers']} answers. These include derived summaries displayed as quotes and corroboration available only on another primary page.", "",
             "The audit checks the relationship described by the source, not mere keyword presence. An unrelated recommendation can quote true facts; a supported excerpt can still fail the user's requested comparison or navigation.", "",
             "## Remaining Failures", "",
             "- S09: the requested first two prior results are not actually compared; reranking changes the referents.",
             "- S11 and S20: faculty profile links are returned instead of actual lab links, although the official pages link those labs.",
             "- S03: Carrubba is returned for language-change research without source support; Soni is relevant.",
             "- S17: additional factual details/wording remain unverified. Missing readable evidence is not automatically proof of fabrication.", "",
             "These are findings, not silent passes. Raw answers and setup turns are preserved in results.json; report.md displays unedited final answers.", "",
             "## Per-Scenario Review", ""]
    rows = {r["case"]["id"]: r for r in results["cases"]}
    for review in audit["cases"]:
        lines += [f"### {review['id']}: {rows[review['id']]['case']['query']}", "",
                  f"Answer: **{review['answer_quality']}**. Hallucination: **{review['hallucination']}**.", "",
                  "Returned-record relevance: " + (", ".join(f"`{key}` = {value}" for key, value in review["records"].items()) or "No records") + ".", "",
                  review["note"], ""]
    lines += ["## Primary Sources and Access Limitations", ""]
    for rid, source in audit["sources"].items():
        lines += [f"### {rid}", "", f"[{source['section']}]({source['url']})", "",
                  f"Access: `{source['access']}`. {source['finding']}", ""]
        if source.get("attempted_url"):
            lines += [f"Original URL with access issue: {source['attempted_url']}", ""]
        if source.get("additional_urls"):
            lines += ["Additional primary sources: " + ", ".join(source["additional_urls"]), ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    audit = json.loads(args.audit.read_text())
    results, summary = validate_and_summarize((args.run_directory / "results.json").read_bytes(), audit)
    (args.run_directory / "source-audit-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (args.run_directory / "source-audit-report.md").write_text(render(results, audit, summary))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
