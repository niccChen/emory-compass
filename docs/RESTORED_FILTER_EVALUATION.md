# Restored Relevance Screening With Agent Fixes

## Current Behavior

The production pipeline again calls the existing relevance screen before top-k ranking, except when comparing explicitly selected previous results. This retains the earlier short-topic/clause matching and contextual stopword fixes without changing their thresholds. The planner's topic extraction, positional reference resolution, actual lab-link answers, evidence allocation, summary labeling, and citation checks from the no-gate change remain intact.

- Fresh searches screen the user's research topic, not appended profile interests or old result titles.
- A multi-topic discovery request can retain a candidate supporting a short explicit topic such as accessibility. This is candidate discovery, not proof that every clause is satisfied.
- Comparisons resolve the requested prior positions first and preserve those subjects and their order. Comparison instructions do not become research requirements.
- Navigation follow-ups remove referential/navigation words for topic matching. They retain the previous subjects and use recorded lab URLs; absent URLs remain unknown.
- Follow-ups containing substantive research constraints still undergo relevance checking. An unrelated follow-up cannot borrow relevance from the previous profiles.
- Explicit department/type and event lifecycle constraints still apply. Ranking and filtering do not prove factual support or qualification.

No evaluation-specific IDs, answer lists, model retraining, or new score cutoffs were added to production logic.

## Unchanged Inputs and Scoring

The original and expanded suites, runner, existing evaluation tests, original relevance tests, and the preceding agent-fix tests were left byte-for-byte unchanged. Four new implementation regression tests were added separately.

| File | SHA-256 before and after |
| --- | --- |
| evaluation/cases.json | `175733729d3000cc9a2eeeb24a1e1867b2eb6935ce7a96c787c4e17ece33549a` |
| evaluation/cases-expanded.json | `d3f3ef2c16d35357c4a7abdb738ac9684ea561561e7be1587d800b03d887f46e` |
| scripts/evaluate_agent.py | `50e164cf2c476affce6a7833ad4bfd8b4a2f15fe14d0faa92decb3c65db33728` |
| tests/test_evaluate_agent.py | `f2c5d6276c2ba19b7150a7446cd5c9c5de2c76281cc7bb4f15942afeec75196d` |
| tests/test_relevance.py | `30a11e6bf3daf3ed9616d830b20286882f7e5abc538730d39ebf4b30ca196ece` |
| tests/test_agent_task_execution.py | `4b4f4a4819bb5e81ad9bd5909c6ade7c017a0a156e35e9987cde980b6d77c9a7` |

The run metadata confirms that suite, runner, catalog, all recorded index/model/training-asset hashes, and LLM mode match the preceding no-gate run. The 24 scenarios still produce 30 calls including setup turns. Both runs use real cached embeddings, FAISS and the learned reranker with `llm_mode=off`; planning, synthesis and verification are heuristic. Live LLM performance is not measured by this comparison.

## Same-Standard Results

| Metric | No gate + agent fixes | Restored gate + agent fixes |
| --- | --- | --- |
| Completed scenarios | 24/24 | 24/24 |
| Selected-reference Hit@5 | 14/14 | 14/14 |
| Macro selected-reference Recall@5 | 1.000 | 1.000 |
| Context routing/working-set checks | 5/6 | 6/6 |
| Explicit empty-result checks | 2/4 | 4/4 |

S19 contributes to both the context and empty-result checks; their denominators are not disjoint. Reference hits are not precision, exhaustive relevance recall, or semantic answer correctness. No human review scores were populated automatically.

## Checked Final Answers

Inspection of the saved outputs, beyond the unchanged automatic metrics:

- **S09:** the setup's first two results are Kristin Williams and Yolanda Rankin. The answer preserves exactly that pair and order, compares their recorded topics, cites their source pages, and does not replace one with another candidate.
- **S10:** only Kristin Williams remains for the accessibility follow-up. The comparison/navigation changes do not disable genuine aspect filtering.
- **S11:** the answer returns Kwon's recorded `https://emory-evgl.github.io/` lab destination and cites the personal-page source.
- **S19 and S21:** both unsupported medieval-poetry queries return no catalog matches. The answers do not claim that no such research exists anywhere outside the catalog.
- **S20:** the answer returns Bruce Levin's `https://www.eclf.net/` and Nic Vega's `https://www.vegalab.org/` with their source biography citations, rather than substituting biography URLs for lab destinations.

This is AI inspection of saved answers and catalog evidence, not a fresh all-sources web audit. Earlier source-review annotations are tied to a different run and were not copied into this run's scores. Source URLs and lab fields were not changed to make the cases pass.

## Remaining Limitations

S03 still returns Clifford Carrubba alongside Sandeep Soni. The earlier official-page audit supported Soni for language change, not Carrubba. Other compound research requests still include partial matches. A perfect reference hit therefore does not establish that all results are relevant. Thresholds remain bootstrap heuristics, not calibrated decision probabilities, and semantic answer verification remains limited in non-LLM mode.

The software test command reports **139 passed, 1 failed, 1 skipped**. All three functional failures recorded in the no-gate report now pass, as do all four newly added restoration tests. The sole failure is the untouched `test_no_extra_relevance_gate_is_called`, added during the explicitly no-gate version: it requires an unsupported query to return candidates and asserts that no gate runs. That architectural expectation contradicts the current request to restore screening. It was not deleted, skipped or rewritten; the suite is therefore not claimed to be entirely green. `git diff --check` passes.

## Artifacts

Current run: `evaluation/runs/restored-filter-agent-fixes-2026-10-20-01/`

Run ID: `42b3667dfdcb3122`

Results SHA-256: `8f63dc24d45052370343bf9d0d463f780bb88e4b952ba1f6247751e193aa96ab`

`report.md` contains unedited final answers; `results.json` includes setup turns, evidence, traces and provenance. The no-gate and earlier gated runs remain available for comparison. Generated runs are ignored by Git and must accompany this document if sharing the historical outputs outside the local workspace.

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 .venv/bin/python scripts/evaluate_agent.py run --suite evaluation/cases-expanded.json --llm-mode off --output evaluation/runs/restored-filter-agent-fixes-new
```
