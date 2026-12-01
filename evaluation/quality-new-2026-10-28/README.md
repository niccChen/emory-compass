# Frozen new-question quality diagnostic

Sixteen AI-authored prompts were frozen before execution, with a catalog snapshot, per-case task rubric and SHA-256 hashes in `freeze.json`. The exact prompts were absent from the existing `evaluation/cases*.json` suites. They were not used to tune the October 27 quality/latency changes. Their feature categories and catalog are familiar to the developer, so this is a new synthetic development evaluation, not an independently authored held-out benchmark. Once inspected, these questions should become regression cases, not be reused as fresh evidence of generalization.

The baseline is commit `0b3f52d`; current code is the uncommitted October 27 optimization, recorded by tracked-diff hash. The baseline backend was exported into an ignored local directory. Both use the same cached real embedding/index/reranker assets, catalog snapshot, configured `gpt-4o-mini`, temperature zero, auto fallback mode, top five results, and fixed October 28 noon Eastern time. Each conversation group starts fresh. No synthetic reference answer or rubric is sent to the Agent. No application behavior is changed in response to these results during this evaluation.

Primary measure is **catalog-based task correctness**: all material requested parts must be present, with correct referents and no unsupported factual assertions. Missing a requested similarity, time, room or explicit caveat fails completeness. A safe fallback can pass if it completes the task. Explicitly unknown answers can be correct where the catalog lacks facts. The reviewer is the Codex developer agent, not independent human annotation. Its review notes must cite the answer and catalog facts; the Agent's own verification status is not used as a gold label. Scores have not been adjudicated by a second reviewer.

Secondary measures: answers containing a material unsupported assertion, top-five hit on predeclared non-exhaustive target IDs, exact emitted citation-label/destination pairs, model calls/errors/fallbacks, total/mean/median warm latency. Target hit is not exhaustive recall or full answer accuracy; source-pair checks are not semantic entailment. An incomplete answer is not automatically a hallucination. A statement limited to the catalog is not an assertion of current external-world truth.

Runs are sequential, baseline first, one sample per question/version. Network/provider variability and order effects are uncontrolled; cold asset load is reported separately. These timings are not load tests, a p95 estimate or causal isolation of every code change. All valid results, including failures and regressions, remain included. A sandbox-blocked interrupted attempt is excluded as an infrastructure failure and recorded in `freeze.json`; its raw artifacts remain local.

Run the production backend against this frozen suite (billable calls, output directory must be new):

```bash
.venv/bin/python scripts/evaluate_new_quality.py --backend backend --suite evaluation/quality-new-2026-10-28/suite.json --output evaluation/runs/new-quality-example --version after
```

After explicit source-based review in `review.json`, reproduce metrics with:

```bash
.venv/bin/python scripts/summarize_new_quality.py
```

Method informed by [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices). Raw paid-model responses are ignored under `evaluation/runs/`. The public catalog/suite, rubric, review notes and aggregate metrics are safe to review in Git; keys/environment files are never included.
