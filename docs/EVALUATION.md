# Agent Evaluation Protocol

Current retrieval-only reporting uses **Hit@1, Hit@3, Recall@3, Precision@3**.
See [the @3 protocol](RETRIEVAL_AT3.txt) for the current configuration and results.
The original @5 pilot protocol below is retained as historical documentation.

## Purpose and scope

Evaluate the actual Plan -> Recall -> Rerank -> Align -> Synthesise -> Verify pipeline, not a separate baseline. The initial suite contains **12 scored scenarios**: six fresh searches, two evidence/availability guardrails, and four multi-turn scenarios. Four setup turns make **16 agent calls** when all scenarios complete. Each scenario starts a new session; only its own setup and follow-up share context.

This is a small regression pilot, not proof of deployment reliability or a held-out benchmark. Reference IDs are draft selected relevant records from the bundled catalog. They are not exhaustive labels, and some topics overlap the reranker's illustrative training labels. Have a teammate check the source passages and reference IDs before presenting scores. Do not edit expected results after seeing outputs just to improve scores. Version changes as a new suite and retain the old run.

## 1. Freeze inputs

- Use `evaluation/cases.json` and the exact catalog snapshot stored with the production FAISS index. The runner exports that snapshot as JSON. This evaluation never writes to Supabase or refreshes live sources. Pass `--catalog path/to/catalog.json` only when that JSON matches the persisted assets.
- The initial suite fixes event filtering to October 20, 2026. The bundled career events are already past at that date; S07 tests empty-catalog handling, not whether Emory has any future events in reality.
- The run saves the catalog and suite, full responses, source passages, alignment rows, stage traces, warnings, timings, Git revision, and file hashes. Source-age verification still uses the actual execution date; this is recorded separately from the event-filter date.
- Assets must already match the catalog. Do not silently rebuild or retrain a model on evaluation labels. If the catalog changes, prepare matching assets deliberately and create a new run.
- Historical pilot: its JSON and index represented 141 records, with ordering/timestamp serialization differences requiring indexed metadata. As of October 27, the catalog has 145 records and canonical compatibility fingerprints normalize ordering and event instants; a separate ordered metadata hash protects vector-to-record mapping. The old workaround is not required for newly prepared assets. Preserve the original pilot snapshot when reproducing its results.

## 2. Run the production pipeline

From the repository root, run the free, non-LLM configuration first:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python scripts/evaluate_agent.py run --llm-mode off --output evaluation/runs/pilot-off-01
```

This uses the real cached embedding model, shared FAISS index, and learned reranker. Planning, answer synthesis, and verification are heuristic in this mode. It is **not an evaluation of generated LLM answers**. Offline mode requires the embedding model to have been downloaded already.

To evaluate LLM-backed planning, synthesis, and verification, configure `OPENAI_API_KEY` and run explicitly:

```bash
.venv/bin/python scripts/evaluate_agent.py run --llm-mode required --output evaluation/runs/pilot-llm-01
```

This makes paid API calls, including multiple calls per turn for evidence verification. Failures are recorded rather than silently replaced by heuristic answers. No-evidence responses still use the production pipeline's deterministic empty-result path; inspect stage traces. Do not combine results from different modes into one score. Existing output directories are never overwritten by `run`.

## 3. Automatic metrics

**Fresh-search Hit@5:** the fraction of the six fresh-search cases with at least one reference record in the top five. A failed call counts as a miss. This answers whether the system found any labeled relevant result.

**Macro reference-set Recall@5:** for each fresh-search case, divide the number of retrieved reference IDs by the number of reference IDs; average across those six cases. These initial cases each have one reference, so Recall and Hit are numerically identical. To claim general Recall@5, first annotate all relevant records per query in the evaluation catalog. Do not label a count of successful queries as exhaustive retrieval recall.

**Context routing and working-set checks:** scored on four contextual scenarios, not all twelve. A pass requires the expected intent/action, correct recall path, nonempty setup/results, and retention within the previous working set when appropriate. The topic-switch case must instead retrieve its new reference target. This is an implementation check, **not proof that a comparison or follow-up answer is semantically correct**.

**Empty-result check:** S07 must return no expired events from the frozen catalog. This does not judge the wording or helpfulness of the response; human review does.

## 4. Human review

Each run creates `review.json`. Inspect every final answer in `report.md` and its complete evidence in `results.json` and `catalog.json`. Do not select only examples favorable to the agent. Where possible, review the answer before looking at the agent's verification label to reduce anchoring. Check original source pages separately if evaluating current-world accuracy; record the access date and any discrepancy with the frozen snapshot.

For each case, enter a reviewer name, evidence notes, and these judgments, then set `reviewed` to `true`:

- `expected_verification`: `supported` when material factual assertions are supported by the provided evidence; `partially_supported` when only some are supported; `unsupported` when the central factual assertion lacks support or conflicts with evidence. A clear empty-result/abstention answer with no documentary evidence is `unsupported` for evidence support, but is not automatically a hallucination.
- `hallucination_present`: `true` if at least one factual assertion is fabricated, contradicts its source, or is asserted as established despite absent evidence. Examples include invented faculty, dates, URLs, recruiting availability, or eligibility. An irrelevant retrieved record alone is a retrieval error, not necessarily a hallucination. A faithful quote can be unhelpful without being fabricated. Leave this field null until checked.
- `context_answer_correct`: for contextual scenarios, whether the final answer addresses the follow-up, respects prior referents, and actually performs the requested comparison/filter/navigation. Correct routing alone is insufficient. Leave null for non-contextual cases.
- `evidence_notes`: quote the precise answer sentence and source passage/record ID supporting the decision. Record missing evidence explicitly. Do not equate a URL's presence with factual support.

These support labels are **not calibrated confidence tiers**. The agent's own verification output is a prediction, not ground truth. One annotation file represents a named review or an explicitly documented adjudicated decision, not an unreported average of multiple raters. For stronger evaluation, have two teammates annotate independently, preserve both files, resolve disagreements, and document the adjudication. No agreement statistic is claimed by this initial pilot.

Regenerate the report after review:

```bash
.venv/bin/python scripts/evaluate_agent.py summarize evaluation/runs/pilot-off-01
```

The tool reports **verification label agreement**, **answers with hallucinations / reviewed answers**, **context answer correctness**, and **review coverage**. Unreviewed answers remain pending. A zero count with zero reviewed answers must never be presented as zero hallucinations. Even 0/12 after review only means none were observed in these twelve answers, not that the system is hallucination-free.

## 5. Presentation

Use `report.md` for the slide/dashboard values. Recommended cards are: scored scenarios; draft-reference Hit@5; support-label categories (3); manually observed hallucinated answers with review denominator. Before review, the last card must read **Pending human review**, not zero.

Show routing checks and human context accuracy separately. Report actual denominators: six retrieval cases, four context cases, and up to twelve manually reviewed final answers. Include the mode, catalog date, and pilot limitation. Screenshot one real success and one real failure or limitation, retaining the exact query, answer, source, and case ID. The runner preserves all responses; never manufacture example outputs or copy numbers from a slide mockup.

## Artifacts

- `results.json`: authoritative complete turn transcripts, raw evidence, case checks, and provenance.
- `catalog.json` and `suite.json`: frozen inputs.
- `review.json`: manual annotation worksheet; pending by default.
- `summary.json` and `report.md`: recomputable summaries and readable exact answers.

Generated runs are ignored by Git by default; share reviewed artifacts deliberately. API keys and environment files are never serialized. This suite evaluates agent behavior, not login, profile saving, browser layout, concurrency, or overall website usability; those require separate software tests.
