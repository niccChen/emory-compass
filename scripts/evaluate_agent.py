# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Run the production agent on frozen scenarios; keep semantic judgments human-rated."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIERS = {"supported", "partially_supported", "unsupported"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_output(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def validate_suite(suite, catalog_ids):
    ids = [case["id"] for case in suite["cases"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario IDs")
    now = datetime.fromisoformat(suite["as_of"])
    if now.tzinfo is None:
        raise ValueError("as_of must include a timezone")
    if not 1 <= suite["top_k"] <= 20:
        raise ValueError("top_k must be between 1 and 20")
    for case in suite["cases"]:
        missing = set(case.get("gold_ids", [])) - catalog_ids
        if missing:
            raise ValueError(f"{case['id']}: unknown gold IDs: {sorted(missing)}")
        if case["category"] == "retrieval" and not case.get("gold_ids"):
            raise ValueError("Retrieval cases need a nonempty reference set")
    return now


def auto_scores(case, turns, error=None, top_k=5):
    response = turns[-1]["response"] if turns and not error else None
    ids = [item["record"]["id"] for item in response["results"]][:top_k] if response else []
    scores = {}
    if case["category"] == "retrieval":
        gold = set(case["gold_ids"])
        scores["hit_at_k"] = int(bool(set(ids) & gold))
        scores["reference_recall_at_k"] = len(set(ids) & gold) / len(gold)
    if "expected_empty" in case:
        scores["empty_result_check"] = bool(response is not None and (not ids) == case["expected_empty"])
    if case["category"] == "context":
        previous = {item["record"]["id"] for item in turns[-2]["response"]["results"]} if len(turns) >= 2 else set()
        plan = response["plan"] if response else {}
        reuse = case["expected_action"] != "retrieve_new"
        recall_modes = {row["mode"] for row in response["trace"] if row["stage"] == "recall"} if response else set()
        checks = {
            "setup_nonempty": bool(previous),
            "intent": plan.get("intent") == case["expected_intent"],
            "action": plan.get("action") == case["expected_action"],
            "recall_path": ("working_set" if reuse else "faiss") in recall_modes,
            "nonempty": bool(ids) or not case.get("expected_nonempty", False),
            "expected_empty": not ids if case.get("expected_empty") else True,
            "working_set_boundary": set(ids).issubset(previous) if reuse else True,
            "topic_switch_target": bool(set(ids) & set(case["gold_ids"])) if case.get("gold_ids") else True,
        }
        scores["context_checks"] = checks
        scores["context_routing_pass"] = bool(response and all(checks.values()))
    return scores


def review_template(results):
    return {
        "run_id": results["run_id"],
        "instructions": "Read docs/EVALUATION.md. Judge final answers against frozen sources, not the agent's label. Leave unknown fields null. Record evidence for every completed review.",
        "reviews": [{"case_id": row["case"]["id"], "reviewer": "", "expected_verification": None,
                     "hallucination_present": None, "context_answer_correct": None,
                     "evidence_notes": "", "reviewed": False} for row in results["cases"]],
    }


def summarize(results, reviews=None):
    rows = results["cases"]
    retrieval = [row["auto"] for row in rows if row["case"]["category"] == "retrieval"]
    contexts = [row["auto"] for row in rows if row["case"]["category"] == "context"]
    summary = {
        "scenarios": len(rows), "completed": sum(not row.get("error") for row in rows),
        "calls_attempted": sum(row["calls_attempted"] for row in rows),
        "retrieval_cases": len(retrieval), "hit_count": sum(row["hit_at_k"] for row in retrieval),
        "hit_at_k": sum(row["hit_at_k"] for row in retrieval) / len(retrieval) if retrieval else None,
        "reference_recall_at_k": sum(row["reference_recall_at_k"] for row in retrieval) / len(retrieval) if retrieval else None,
        "context_cases": len(contexts), "context_routing_passes": sum(row["context_routing_pass"] for row in contexts),
        "reviewed_answers": 0, "verification_correct": 0, "hallucinated_answers": 0,
        "context_answers_reviewed": 0, "context_answers_correct": 0,
    }
    if not reviews:
        return summary
    if reviews.get("run_id") != results["run_id"]:
        raise ValueError("Review belongs to a different run")
    by_id = {row["case"]["id"]: row for row in rows}
    seen = set()
    for review in reviews["reviews"]:
        cid = review["case_id"]
        if cid in seen or cid not in by_id:
            raise ValueError(f"Duplicate or unknown review case: {cid}")
        seen.add(cid)
        if not review.get("reviewed"):
            continue
        row = by_id[cid]
        if row.get("error") or not row["turns"]:
            raise ValueError(f"Cannot grade a failed scenario: {cid}")
        if (review.get("expected_verification") not in TIERS
                or type(review.get("hallucination_present")) is not bool
                or not review.get("reviewer", "").strip() or not review.get("evidence_notes", "").strip()):
            raise ValueError(f"Incomplete human review: {cid}")
        summary["reviewed_answers"] += 1
        summary["verification_correct"] += review["expected_verification"] == row["turns"][-1]["response"]["verification"]["status"]
        summary["hallucinated_answers"] += review["hallucination_present"]
        if row["case"]["category"] == "context":
            if type(review.get("context_answer_correct")) is not bool:
                raise ValueError(f"Context answer judgment required: {cid}")
            summary["context_answers_reviewed"] += 1
            summary["context_answers_correct"] += review["context_answer_correct"]
    return summary


def report(results, summary):
    k = results["suite"]["top_k"]
    n = summary["reviewed_answers"]
    def fraction(a, b):
        return f"{a}/{b} ({100*a/b:.1f}%)" if b else "Pending / not applicable"
    lines = ["# Emory Compass Evaluation", "",
             f"Run: `{results['run_id']}`. Mode: **{results['metadata']['llm_mode']}**. Catalog records: {results['metadata']['catalog_records']}.",
             f"Event filtering as of: `{results['suite']['as_of']}`.", "",
             "**Pilot results with draft reference labels, not a validated held-out benchmark.** The catalog and labels require independent review; some topics overlap illustrative reranker training. These results do not measure open-web coverage.", "",
             "| Metric | Result |", "| --- | --- |",
             f"| Scenarios completed | {summary['completed']}/{summary['scenarios']} |",
             f"| Agent calls attempted, including context setup | {summary['calls_attempted']} |",
             f"| Fresh-search Hit@{k} (draft reference sets) | {fraction(summary['hit_count'], summary['retrieval_cases'])} |",
             f"| Macro reference-set Recall@{k} | {summary['reference_recall_at_k']} |",
             f"| Context routing and working-set checks | {fraction(summary['context_routing_passes'], summary['context_cases'])} |",
             f"| Context answer correctness (human) | {fraction(summary['context_answers_correct'], summary['context_answers_reviewed'])} |",
             f"| Verification label agreement (human) | {fraction(summary['verification_correct'], n)} |",
             f"| Answers with hallucinations (human) | {fraction(summary['hallucinated_answers'], n)} |",
             f"| Human review coverage | {n}/{summary['scenarios']} |", "",
             "The three support labels are not calibrated confidence levels. Pending review is not zero hallucinations. Hit and reference Recall coincide only when each case has a single reference; broader recall requires exhaustive relevance labels.", "",
             "## Cases", "", "| ID | Type | Query | Automatic checks |", "| --- | --- | --- | --- |"]
    for row in results["cases"]:
        case = row["case"]
        value = row.get("error") or json.dumps(row["auto"], ensure_ascii=False)
        lines.append(f"| {case['id']} | {case['category']} | {case['query'].replace('|', '/')} | {value.replace('|', '/')} |")
    lines += ["", "## Full Responses and Evidence", "",
              "Answers below are unedited. Review every final answer, including unsuccessful cases, using review.json. Setup turns are included in results.json."]
    for row in results["cases"]:
        case = row["case"]
        lines += ["", f"### {case['id']}: {case['query']}", "", f"Review focus: {case['review_focus']}", ""]
        if row.get("error"):
            lines += [f"Failed: {row['error']}"]
            continue
        response = row["turns"][-1]["response"]
        lines += [response["answer"], "", f"Agent label: `{response['verification']['status']}` ({response['verification']['mode']}).", "", "Evidence:"]
        for evidence in response["evidence"]:
            lines += [f"- `{evidence['record_id']}`: {evidence['source_url']}", f"  > {evidence['source_excerpt']}"]
    return "\n".join(lines) + "\n"


def run(args):
    sys.path.insert(0, str(ROOT / "backend"))
    from app.agent.pipeline import run_search
    from app.agent.runtime import load_runtime
    from app.models import OpportunityRecord, SearchRequest
    from app.services.catalog import CatalogRepository, load_catalog
    from app.settings import Settings

    suite = read_json(args.suite)
    settings = Settings(compass_llm_mode=args.llm_mode, compass_catalog_source="json")
    if args.catalog:
        catalog_path = Path(args.catalog).resolve()
        catalog = load_catalog(str(catalog_path))
        catalog_bytes = catalog_path.read_bytes()
        catalog_origin = str(catalog_path)
    else:
        import pandas as pd
        catalog_path = settings.resolve_path(settings.compass_index_dir) / "metadata.parquet"
        catalog = CatalogRepository([OpportunityRecord.model_validate_json(row) for row in
                                     pd.read_parquet(catalog_path)["record_json"]])
        catalog_bytes = (json.dumps([record.model_dump(mode="json") for record in catalog.list_all()], indent=2) + "\n").encode()
        catalog_origin = "persisted FAISS metadata snapshot"
    now = validate_suite(suite, {record.id for record in catalog.list_all()})
    if args.llm_mode == "required" and not settings.openai_api_key:
        raise ValueError("LLM evaluation requires OPENAI_API_KEY. No heuristic fallback will be substituted.")
    output = Path(args.output).resolve()
    if output.exists():
        raise ValueError("Output directory already exists; choose a new run directory to preserve prior evidence.")
    print("Loading production embedding model, FAISS index and learned reranker...", flush=True)
    runtime = load_runtime(catalog, str(settings.resolve_path(settings.compass_index_dir)),
                           str(settings.resolve_path(settings.compass_reranker_path)), settings.compass_embedding_model)
    assets = [settings.resolve_path(settings.compass_index_dir) / name for name in ("index.faiss", "manifest.json", "metadata.parquet")]
    model_path = settings.resolve_path(settings.compass_reranker_path)
    assets += [model_path, model_path.with_suffix(".json"), settings.resolve_path(settings.compass_training_path)]
    metadata = {
        "created_at": datetime.now().astimezone().isoformat(), "git_commit": git_output("rev-parse", "HEAD"),
        "tracked_changes_present": bool(git_output("status", "--porcelain", "--untracked-files=no")),
        "catalog_records": len(catalog.list_all()), "catalog_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
        "catalog_origin": catalog_origin,
        "suite_sha256": digest(args.suite), "runner_sha256": digest(__file__),
        "llm_mode": args.llm_mode, "openai_model": settings.openai_model if args.llm_mode == "required" else None,
        "embedding_model": settings.compass_embedding_model, "reranker_metadata": runtime.reranker.metadata,
        "assets_sha256": {str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name: digest(path) for path in assets},
        "time_caveat": "Event filtering uses as_of; source-age verification still uses the actual execution date. Model/API outputs may vary.",
    }
    run_id = hashlib.sha256((metadata["created_at"] + metadata["suite_sha256"] + metadata["catalog_sha256"]).encode()).hexdigest()[:16]
    results = {"run_id": run_id, "suite": suite, "metadata": metadata, "cases": []}
    output.mkdir(parents=True)
    (output / "catalog.json").write_bytes(catalog_bytes)
    write_json(output / "suite.json", suite)
    for case in suite["cases"]:
        turns, session, error, attempted = [], "", None, 0
        for query in [*case.get("setup_queries", []), case["query"]]:
            started = time.monotonic()
            attempted += 1
            try:
                response = run_search(SearchRequest(query=query, session_id=session, top_k=suite["top_k"]),
                                      catalog, runtime=runtime, settings=settings, now=now)
                session = response.session_id
                turns.append({"query": query, "latency_seconds": round(time.monotonic() - started, 3),
                              "response": response.model_dump(mode="json")})
            except Exception as exc:
                # Do not serialize provider exception bodies, which may contain credentials or request data.
                error = f"{type(exc).__name__} on turn {attempted}; inspect locally before rerunning"
                break
        row = {"case": case, "turns": turns, "error": error, "calls_attempted": attempted,
               "auto": auto_scores(case, turns, error, suite["top_k"])}
        results["cases"].append(row)
        write_json(output / "results.json", results)
        print(f"{case['id']}: {error or row['auto'] or 'awaiting human review'}", flush=True)
    write_json(output / "review.json", review_template(results))
    summary = summarize(results)
    write_json(output / "summary.json", summary)
    (output / "report.md").write_text(report(results, summary), encoding="utf-8")
    print(f"Report: {output / 'report.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("run")
    command.add_argument("--suite", default=str(ROOT / "evaluation/cases.json"))
    command.add_argument("--catalog", help="Optional JSON catalog; by default use the exact persisted FAISS metadata snapshot.")
    command.add_argument("--llm-mode", choices=["off", "required"], default="off")
    command.add_argument("--output", required=True)
    command = commands.add_parser("summarize")
    command.add_argument("run_dir")
    args = parser.parse_args()
    if args.command == "run":
        run(args)
    else:
        folder = Path(args.run_dir)
        results, reviews = read_json(folder / "results.json"), read_json(folder / "review.json")
        summary = summarize(results, reviews)
        write_json(folder / "summary.json", summary)
        (folder / "report.md").write_text(report(results, summary), encoding="utf-8")
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
