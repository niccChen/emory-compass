# Follow-up and evidence fixes — October 28, 2026

> 后续更新：本文件保留较早历史状态；本轮修复与精确最终验收请以 [ACCEPTANCE_2026-10-28.md](ACCEPTANCE_2026-10-28.md) 和 HANDOFF.md 顶部为准。
## GitHub status

The preceding model-call/citation optimization was pushed to `main` as `9b2e4a0`, on top of the teammate's My Space UI commit `06b382a`. Before that push, `make check` passed (307 backend tests, 14 frontend tests, type checking and build). The 25 staged files were checked against configured credential values and credential patterns; none were found. Environment files, private worklogs and ignored raw runs were excluded. Slide-edit instructions were not included.

The new fixes below are local changes after that push, not part of `9b2e4a0`.

## What changed

- Laboratory/online paraphrases and singular previous-professor link questions retain the current people. Pure lab navigation reads catalog metadata without remote model calls, including a clear distinction between a missing lab URL and no lab existing.
- Questions about prior subjects' paid positions, funding or event attendance retain their subjects even when the requested fact is unknown. Explicit new searches, comparisons and filters are not replaced by this fact-question guard. A singular `that talk` resolves to the leading prior event. `First-year student` is not an ordinal selection of the first person.
- Chinese requests receive an explicit Chinese generation constraint and validation, with a Chinese catalog fallback. Explicit requests for English take precedence over Chinese input text.
- Exact-source checks and semantic review remain. Additional narrow guards apply to generated suggestions as well as explicit comparisons: duplicate excerpts are not independent corroboration, listed locations cannot automatically become lab/office locations, omitted interests do not prove negative expertise, and unsupported prestige/breadth claims trigger safe catalog fallback. Evidence-only suffixes such as `Evidence: E1, E2` are removed; genuine scientific uses of E1 remain supported by existing tests.
- Workshop event filters are grounded in explicit career/academic wording instead of trusting an arbitrary academic-only model choice. Requests explicitly asking for faculty keep faculty scope.
- Following observed API timeouts, a request-scoped connection breaker stops later remote stages from independently waiting again after a connection/timeout failure. The next user question gets a fresh attempt. If an outage prevents an empty search from being completed, the response explains service unavailability rather than claiming no catalog match. This does not fix an upstream outage or eliminate the first SDK timeout/retry wait.

## Fixed-suite regression results

The original sixteen prompts, catalog, target IDs and strict task rubric were unchanged. These cases have now been used for debugging, so they are regression evidence, not unseen accuracy evaluation. All valid runs remain available, including regressions and upstream timeouts. Scores are a single Codex catalog-based review, not independent human annotation.

| Run | Task correct | Answers with unsupported assertions | Mean / median seconds | Model-stage invocations / errors |
| --- | ---: | ---: | ---: | ---: |
| Earlier optimization, before these fixes | 10/16 | 2/16 | 5.270 / 5.539 | 49 / 0 |
| First follow-up fixes (`postfix`) | 12/16 | 4/16 | 5.540 / 6.200 | 53 / 0 |
| Added claim guards (`postfix-final`) | 15/16 | 0/16 | 4.577 / 4.952 | 50 / 0 |
| Added workshop filter (`postfix-release`) | 15/16 | 0/16 | 28.884 / 6.393 | 52 / 6 |

The first fix run restored routing, but exposed location-label, praise and negative-expertise overclaims; those failures drove the claim guards. The second run retained a workshop misclassification failure, which drove the explicit type guard. The last full run fixed that workshop case but hit six `APITimeoutError` stage failures across N07 and N08. N07 failed to complete its Chinese retrieval task; it remains a failure in the 15/16 score. N08 still completed through a catalog fallback but took 265.544 seconds. N07 took 120.920 seconds. All those times are included: no latency improvement is claimed for the last full run.

The last full run has 14/15 predeclared target hits and 23/23 exact emitted citation pairs. These measure bounded target presence and URL integrity, not exhaustive recall or factual entailment. Zero unsupported assertions observed in that run is not proof of a hallucination-free Agent.

A separate N07 connectivity-recovery smoke returned relevant Chinese prose in 9.530 seconds, but added unsupported evaluative wording (`显著的研究`). This is retained as an imperfect smoke, not substituted into the full-run score. The praise variant was then blocked by an additional offline regression test. The connection breaker, clear outage response and conservative explicit-faculty exemption were also completed after the last full run and tested separately. There is no claim that the exact final code achieved 16/16 in a new complete live run.

## Final-code checks

- 340 backend tests passed, one skipped and one expected failure. This includes 33 new regression cases relative to the pushed version, timeout recovery across requests, outage wording, explicit language preference, link paraphrases, unknown qualification facts, first-year disambiguation and workshop type scope.
- Frontend remains unchanged in this phase. Its 14 tests, TypeScript check and production build passed during the fix work.
- The running localhost API was checked after the final changes using restore + link follow-ups for Corbett/Liu and Joyce Ho, with no account-data mutations or model calls for those navigation requests.
- The fixed suite was not rewritten, previous reviews were not relabeled, and all three post-fix full runs are retained. Final raw model outputs and public review notes are available separately; credentials were never serialized.

## Artifacts and reproduction

- [All post-fix answers and reviews](../evaluation/quality-new-2026-10-28/postfix-answers.md)
- [Metrics for all retained runs](../evaluation/quality-new-2026-10-28/postfix-metrics.json)
- Per-run reviews: `postfix-review.json`, `postfix-final-review.json`, `postfix-release-review.json` in the same evaluation directory.
- Ignored full evidence/traces: `evaluation/runs/new-quality-2026-10-28-{postfix,postfix-final,postfix-release}-live/`.
- The separate recovery smoke and per-run provenance remain under ignored `evaluation/runs/`.

```bash
.venv/bin/python scripts/summarize_new_quality.py --extra-version postfix --extra-version postfix-final --extra-version postfix-release --output postfix-metrics.json
```

Broader quality and outage resilience still need independent review and fresh questions. Narrow text guards do not replace semantic review, complete source coverage or an upstream availability guarantee.
