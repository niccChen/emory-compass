# Agent Fixes Without a Relevance Gate

## Changes

The production pipeline no longer imports or calls `relevant_records`. No keyword-coverage threshold, semantic-similarity threshold, or replacement relevance cutoff removes candidates. The learned reranker still orders the coarse-recall pool and returns top-k. Explicit department/type constraints and event lifecycle constraints remain. The old standalone relevance helper remains in the repository only so its existing regression tests can still run unchanged; it is not used by the agent.

The fixes are in the existing stages:

- **Plan:** separate faculty-search instructions and explicit department names from the topic supplied to recall/reranking. Preserve substantive constraints and negation. Pure browsing retains its original query.
- **Plan/context:** resolve ordinal references in the previous displayed order, before any reordering. Comparisons and referential follow-ups preserve those selected identities and their prior order. Aspect queries still rerank the working set, without a hidden cutoff.
- **Align:** make structured destination links available as evidence, including the source profile URL and the separately stored lab URL. A stored destination is not a newly fetched webpage.
- **Evidence selection:** provide one snippet per candidate before allocating extra snippets, so a default five-result answer does not silently omit the fifth person from an eight-snippet context.
- **Synthesise:** comparisons explicitly contrast catalog descriptions and shared/distinct research tags. Lab-navigation answers return stored lab URLs, or explain that the supplied catalog has none. Summaries are no longer formatted as verbatim quotes. Ranked candidates are not claimed to satisfy every requested condition.
- **Verify:** allow only evidence-backed destination URLs as well as source citation URLs. Arbitrary invented URLs remain rejected. The heuristic verifier is still an overlap/provenance check, not semantic task-completion assurance.

No model assets, training labels, catalog contents, or evaluation labels were edited. There is no retraining on evaluation answers and no new baseline path.

## Unchanged Evaluation Contract

Both the original 12-scenario suite and expanded 24-scenario suite remain byte-for-byte unchanged. The 24-scenario suite makes 30 calls including six setup turns. Scoring code and existing software tests were not modified in this change. Twelve additional software test instances check the agent fixes; they do not replace the existing assertions.

SHA-256 values captured before and after this change:

| File | SHA-256 |
| --- | --- |
| evaluation/cases.json | `175733729d3000cc9a2eeeb24a1e1867b2eb6935ce7a96c787c4e17ece33549a` |
| evaluation/cases-expanded.json | `d3f3ef2c16d35357c4a7abdb738ac9684ea561561e7be1587d800b03d887f46e` |
| scripts/evaluate_agent.py | `50e164cf2c476affce6a7833ad4bfd8b4a2f15fe14d0faa92decb3c65db33728` |

The earlier gated run recorded an older runner-file hash because report explanatory text was corrected after that run, before this change. Its scoring functions were not changed in this work; both old and new saved results were summarized with the same frozen current scorer to check the comparison. The catalog SHA-256 and all recorded index/model/training asset hashes match across the runs.

Both runs use `llm_mode=off`: real cached embeddings, FAISS and the learned linear reranker; heuristic planning, synthesis and verification. This is a controlled comparison, not a live-LLM quality evaluation. LLM evidence/prompt integration has unit-test coverage, not a paid API integration run.

## Results

| Unchanged metric | Gated run | No-gate agent fixes |
| --- | --- | --- |
| Completed scenarios | 24/24 | 24/24 |
| Selected-reference Hit@5 | 14/14 | 14/14 |
| Selected-reference macro Recall@5 | 1.000 | 1.000 |
| Context routing/working-set checks | 6/6 | 5/6 |
| Explicit empty-result checks | 4/4 | 2/4 |

These metrics are not exhaustive retrieval recall or semantic answer accuracy. S19 belongs to both the context and empty-result checks, so their failures are not disjoint.

**Final run:** `evaluation/runs/agent-no-relevance-gate-2026-10-20-03/`

**Run ID:** `bc96886997716245`

**results.json SHA-256:** `531fb6d213adf062ad9324e45d823a9dc2579933a16686097aa45cc2b72579b0`

The intermediate no-gate runs ending in `-01` and `-02`, and the earlier gated runs, are retained rather than overwritten. Generated run folders are ignored by Git; the historical transcripts must accompany this document if it is shared outside the local workspace.

## Direct Output Inspection

This is an AI inspection of execution and frozen-catalog evidence, not a new all-sources web audit or human rating. The earlier source audit is bound to a different run and must not be reused to grade these changed answers.

- **S09:** the new setup's first two results are Yolanda Rankin and Dishita Turakhia. The final comparison preserves exactly that pair and order, identifies their shared HCI catalog tag, and contrasts their recorded interests with citations. It does not silently substitute another pair. This repairs task execution; it does not prove both initial recommendations fully meet the original accessibility request.
- **S11:** returns Kwon's recorded `https://emory-evgl.github.io/` destination with the personal-page source citation. Other prior candidates with no lab URL are explicitly marked as missing in the catalog, not asserted to have no lab.
- **S20:** returns stored lab destinations including `https://www.vegalab.org/` and `https://www.eclf.net/`, instead of repeating research excerpts and biography URLs. It also reports the other prior candidates' known/missing destinations.
- **S18:** removing search-instruction words from ranking changed the top five from Rankin, Julian, Turakhia, Williams, Rho in no-gate run 01 to Rankin, Turakhia, Williams, Rho, Emami in the final run. This is an ordering observation, not a new relevance-precision claim.

## Failures Retained

- **S19:** an unsupported medieval-poetry follow-up still returns prior candidates instead of the required empty result. Both the context and empty-result checks fail.
- **S21:** a fresh CS/medieval-poetry query still returns candidates. The empty-result check fails. A top-k ranker without a semantic no-answer decision can return irrelevant items even when no useful match exists.
- **S10:** routing passes and Williams ranks first, but other candidates remain. The answer acknowledges uncertainty yet does not actually fulfill "only show those focused on accessibility." Routing success must not be reported as semantic correctness.
- The heuristic verifier can label a faithful but irrelevant answer supported because it checks overlap with evidence, not whether it answers the question. Three output labels are not calibrated confidence levels.
- The reranker is still trained on only 12 illustrative cases / 45 rows. Its scores are not validated relevance probabilities on this larger catalog. This work does not silently change or retrain it to improve test scores.

Software test result: **133 passed, 3 failed, 1 skipped**. The three unchanged failures are:

1. `test_no_match_stops_generation_and_does_not_pollute_session`
2. `test_followup_topic_is_checked_without_old_profile_terms`
3. `test_aspect_followup_keeps_match_but_rejects_unrelated_records`

They expose the remaining unsupported-topic and aspect-selection behavior. None was deleted, skipped or weakened to turn the suite green. All twelve newly added software test instances pass. `git diff --check` passes.

## Reproduce

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python scripts/evaluate_agent.py run --suite evaluation/cases-expanded.json --llm-mode off --output evaluation/runs/agent-no-relevance-gate-new
```

Keep the same cached catalog/model assets for a comparable run. The run's `report.md` contains unedited final answers, and `results.json` preserves setup turns, evidence, verification, traces and provenance. Further semantic reasoning improvements must be evaluated against these same failures, not an easier replacement suite.
