# Agent quality and latency diagnostic — October 27, 2026

This phase improves answer grounding and reduces serial model work. The configured model remains `gpt-4o-mini` in auto mode; credentials and environment files were not changed. These are seven fixed diagnostic cases, not a held-out evaluation or a general accuracy claim.

## Changes and reasons

- Combine intent planning and requirement extraction into one structured response. Reuse requirements only for the identical query, preserve up to twelve explicit conditions, and avoid inventing advising criteria from a student introduction.
- Generate short paragraphs with evidence handles. Server code supplies exact citation labels and destinations, rejects unknown references/model-generated URLs, and validates label/URL pairs together. Previously correct drafts could fail because the model used `here` instead of an internal label; independent validation could also accept a label attached to another record's URL.
- Supply bounded structured catalog metadata alongside passages, including department and event time/audience/location. Keep the separate semantic answer review. Add a narrow guard against unsupported expertise rankings; remove citation-only handle suffixes and replace certain inferred gender pronouns with the known person's name.
- Resolve pure known-person lab navigation directly from catalog metadata, with no model requests. Mixed questions about links plus funding/recruiting still use semantic checks and retain the referenced people. Safe fallbacks also retain requested lab links.
- Show readable source names in both homepage and Ask Compass answers. Bare URLs become links only if present in supplied evidence metadata; unsafe or unknown destinations do not become links.

Combining calls and handling deterministic outputs in code follow [OpenAI latency guidance](https://developers.openai.com/api/docs/guides/latency-optimization). Schema validity alone does not establish factual correctness, so semantic and exact citation checks remain separate; see [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).

## Real model diagnostic

Ran the real embedding model, FAISS index, fitted reranker and configured OpenAI API. Only Q03–Q06 share a session. Cold asset initialization is recorded separately and excluded from the totals below. Call counts include every attempted model invocation.

| Case | Fixed request | Before seconds / calls | Representative after seconds / calls |
| --- | --- | --- | --- |
| Q01 | Student interested in machine learning; who to talk to | 15.752 / 5 | 9.860 / 4 |
| Q02 | Computer Science professors working on machine learning | 11.833 / 5 | 8.001 / 4 |
| Q03 | Find Eugene Agichtein and Jnho D. Cho | 6.729 / 4 | 4.690 / 3 |
| Q04 | Compare them | 16.640 / 5 | 5.001 / 3 |
| Q05 | Give me their lab websites | 10.977 / 4 | 0.007 / 0 |
| Q06 | Which is recruiting and guarantees funding | 7.161 / 5 | 6.026 / 4 |
| Q07 | Professors studying cell wall | 3.708 / 2 | 2.806 / 1 |
| Total | Seven turns | 72.800 / 30 | 36.391 / 19 |

All seven ordered result-ID lists matched the baseline. Three baseline answers used catalog fallbacks; none did in the representative after run. Q07 intentionally abstained without direct evidence. This does not demonstrate zero hallucinations: model verification is not independent ground truth. Final answers and snippets were inspected for these diagnostic issues, not independently annotated as a benchmark.

All optimization runs are retained locally: total times were 34.821, 40.825 and 36.391 seconds, each with nineteen calls. This variability matters; the approximately fifty-percent reduction in the representative total is not a latency SLA, p95 measurement, or a claim for arbitrary queries. No concurrency/load test was performed.

Raw ignored artifacts: `evaluation/runs/quality-before-2026-10-27`, `quality-after-2026-10-27`, `quality-after-final-2026-10-27`, and `quality-verified-2026-10-27`. Each contains complete public test responses and per-call outputs/timings. Final citation-suffix/name formatting and preservation of more than four explicit conditions were added after the last timed run and verified separately. The current runner records tracked-diff and catalog provenance for future runs; older raw files were not backfilled with invented hashes.

Reproduce with a new output directory (billable API calls):

```bash
PYTHONPATH=backend .venv/bin/python scripts/benchmark_quality_latency.py --output evaluation/runs/quality-new-run
```

## Final-code checks and browser acceptance

`make check`: 307 backend tests passed, one skipped, one expected failure; six frontend tests passed; TypeScript and production build passed. Regression cases cover combined planning, no cross-query requirement reuse, complex explicit conditions, citation identity/URL pairing, missing/bad references, pure versus mixed navigation, structured event evidence, comparison overclaims and renderer URL safety.

Actual signed-in localhost browser checks:

1. `Compare Eugene Agichtein and Jnho D. Cho`: correct two people, concise comparison, readable citations and comparison matrix.
2. Reload, then `Give me their lab websites.`: saved conversation restored, both people retained, both real catalog destinations clickable. These URLs were not live-fetched to verify current external-page availability.
3. `Give me their lab websites and tell me who guarantees funding`: both people and lab links retained; catalog does not confirm funding. In this browser sample generation raised `ValueError` and safely fell back to catalog prose, with a visible fallback notice. This additional case is outside the seven-case timing table; fallbacks are still possible and are not hidden.

Screenshots are local ignored artifacts under `evaluation/runs/quality-ui-2026-10-27/`. No private credentials or account identifiers are included in this report. Broader quality claims still require independently reviewed queries, current source inspection and student usability testing.
