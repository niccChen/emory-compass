# Expanded Agent Evaluation

For the current website-reviewed retrieval-only evaluation at cutoff 3, use
[RETRIEVAL_AT3.txt](RETRIEVAL_AT3.txt). The @5 development protocol below is historical.

## Scope

The original protocol in EVALUATION.md describes the unchanged 12-scenario pilot. Version 2, `evaluation/cases-expanded.json`, retains all 12 cases and adds 12. It has 14 fresh searches, six multi-turn scenarios and four guardrail scenarios: 24 scored final answers and 30 calls including setup turns.

This is a development regression suite, not a held-out benchmark. Reference labels were selected from known catalog records, not an exhaustive relevance census. At least one case has multiple references, so Hit@5 and reference-set Recall@5 need not be identical. Context routing checks do not judge whether the final answer performs the requested task.

## Fixes Under Test

- Explicit short topics in a multi-topic discovery query are no longer drowned out by longer topic phrases. Full support for one clause permits a candidate, but does not mean it satisfies all query requirements. Source review therefore distinguishes full, partial and unrelated matches.
- Handshake registration-help queries route to career resources rather than only event listings. Actual upcoming-event searches still use event filtering.
- Negative follow-up tests require an empty result, not just a working-set subset. Empty results cannot trivially pass an expected-nonempty scenario.
- Follow-up navigation ignores referential/function words without removing real topical constraints. Comparisons preserve the existing working-set search path; actual comparison correctness is reviewed separately.

## Reproduce

Use the indexed catalog snapshot and already matching cached assets. Do not refresh the live database or retrain on test labels during evaluation.

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python scripts/evaluate_agent.py run --suite evaluation/cases-expanded.json --llm-mode off --output evaluation/runs/expanded-off-new
```

The October 20 run is `evaluation/runs/expanded-off-2026-10-20-02/`. The earlier run remains alongside it. Mode `off` uses real embedding recall and the learned reranker, but heuristic planning, answer synthesis and verification. These results do not measure LLM generation quality.

## Source Review

`evaluation/source-audit-2026-10-20.json` is an **AI source audit**, not human evaluation. It covers every final-turn returned record and answer, records access limitations, and is bound to the exact run ID and results-file SHA-256. It does not populate the human review worksheet.

The review procedure is:

1. Read the original query, setup turns, returned records, exact answer and cited passages.
2. Visit the linked primary page. Inspect research descriptions or actual resource instructions, not isolated matching words.
3. Judge each returned record as full, partial, unrelated or unverifiable for that query. For referential follow-ups, check identity separately from whether the answer completed the requested action.
4. Review factual assertions and citations. Distinguish fabricated/contradicted facts, unresolved facts, relevance failures and catalog summaries incorrectly formatted as quotations.
5. Record page URL, relevant section, access limitations and a reason for every assessment. If the direct page cannot be read, explicitly identify any alternate official page or indexed extract used.
6. Preserve both successes and failures. Do not interpret a successful reference hit as proof that every recommendation is relevant, and do not interpret an empty catalog response as a complete live-web search.

Generate the source-review report independently of human review:

```bash
.venv/bin/python scripts/summarize_source_audit.py evaluation/runs/expanded-off-2026-10-20-02 evaluation/source-audit-2026-10-20.json
```

This writes `source-audit-report.md` and `source-audit-summary.json`. A different run needs its own source audit; reusing stale annotations is rejected. The original `report.md` retains unedited final answers, and `results.json` retains all setup turns and pipeline traces.

## Interpretation

Report automatic routing/hit checks and source-backed answer judgments separately. The October 20 audit identifies unresolved comparison referents, missing actual lab links, partial/irrelevant recommendations, and citation-provenance issues. These findings remain failures or limitations even when all selected-reference hits pass. Three verifier output labels are not calibrated confidence tiers, and this review does not establish verification-label accuracy.

Generated runs are ignored by Git. The versioned audit and suite are not sufficient to reproduce their historical transcripts without the corresponding run artifacts. No independent human agreement or production-wide hallucination rate is claimed.
