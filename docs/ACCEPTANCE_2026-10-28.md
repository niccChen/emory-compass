# Local acceptance and fixes — 2026-10-28 (America/New_York)

## Status

Validated on `main` from base commit `9b2e4a0`, with the application patch identified by the final-source manifest below. This report accompanies the subsequent user-authorized commit and push of the fixes; no deployment or cloud migration was performed. Previous user changes are preserved. The exact final `budget-handoff` run completed both suites with unchanged source hashes. Catalog-based single-developer review found **16/16 original regression tasks and 12/12 additional regression tasks complete**. Both sets have been used for debugging; this is not independent or overall-100%-accuracy evidence.

## Changes completed in this session

- Added `COMPASS_LLM_REQUEST_TIMEOUT` (default 45 seconds shared from the first remote stage). Each model stage is also bounded by `COMPASS_LLM_TIMEOUT` (existing default 30 seconds). SDK retries are disabled. Async I/O is cancelled on timeout and its client is closed; later stages stop remote calls after API errors or deadline exhaustion. Each new question starts fresh. Local retrieval, cold assets, synchronous setup, cleanup and browser rendering are outside the model wait budget; this is not a hard 45-second end-to-end SLA.
- Preserved the configured model and private environment files. Retry/timeout integration was checked against [official OpenAI Python documentation](https://developers.openai.com/api/reference/python) and installed SDK/LangChain source.
- Fixed `laboratory homepage ... that person` follow-ups to retain the prior faculty member and distinguish missing lab links from no lab existing.
- Event relevance checks retain actual date/location/audience metadata, and ignore event-field question words only within event-only scope. Safe catalog fallbacks retain the bounded event time, location and audience fields instead of dropping them.
- Added conservative checks for unsupported negative expertise, faculty statements inferred from catalog omissions, relative research emphasis, undated sabbaticals presented as current whereabouts, missing timezone in generated clock times, and two excerpts presented as two sources. Drafts with unresolved gendered pronouns fall back rather than assigning identity attributes; existing unambiguous name substitution is preserved.
- Shared-interest assertions now require the claimed topic in every compared person's evidence, preventing unioned-profile misattribution. A comparison fallback can state the bounded neural/neuronal topic connection only when those terms occur in every compared profile. It does not assert collaboration or interchangeable expertise. Project-supervision fallbacks explicitly state that the requested fit is not established.
- Clarified My Space's seven-day counting window, earliest-four deadline list and profile heading. Fixed mobile grid minimum sizing: browser viewport 390px previously had document width 460px; after the fix both widths were 390px.
- Corrected outdated setup/profile/context-recovery descriptions in `SEARCH_WORKSPACE.md` and `MY_SPACE.md`; updated architecture and handoff checkpoints.

## Verification

- Full `make check`: **368 backend passed, 1 skipped, 1 xfailed; 14 frontend passed; TypeScript and production build passed**. See final logs under `evaluation/runs/browser-acceptance-2026-10-28/`; backend tests include deadline exhaustion, next-question recovery, real SDK + mock stalled transport cancellation/client closure, invalid timeout settings, new contextual/event/claim guards, timezone preservation and comparison fallback.
- Separate read-only live database check: `COMPASS_TEST_POSTGRES=1 PYTHONPATH=backend .venv/bin/pytest -q tests/test_catalog_source.py::test_postgres_catalog_matches_json`: **1 passed**. It compares the public live catalog against JSON; it does not validate authenticated student data.
- Browser tested in a dedicated guest workspace: faculty search; selection and side-by-side comparison; old session invalidation during API hot reload; refresh restoration and continued comparison; saving a faculty member; creating a clearly labeled synthetic QA task; editing its deadline; completing it; refresh persistence; archiving/restoring/reopening a conversation; lab-link follow-up after recovery; and My Space at 390px. Viewport restored afterwards.
- A QA saved professor and completed synthetic task remain in that guest browser for review. No real application was submitted and no account records were mutated. Browser-local persistence is not physical cross-device verification.
- Screenshots and logs: `evaluation/runs/browser-acceptance-2026-10-28/` (ignored, local).

## Live evaluation method and retained failures

The original sixteen-case suite and catalog freeze were not changed. Twelve additional prompts/rubrics were frozen before their first run, using the familiar catalog and same feature families. They then exposed failures and were used to repair code, so both sets are now regression sets. Scoring is explicit single-developer Codex catalog review, not independent human gold, not the Agent's self-verification status, and not an estimate of general accuracy. Dependent conversational turns are not independent samples.

Each run uses configured `gpt-4o-mini`, auto mode, real cached embeddings/FAISS/reranker, top five, and the same frozen October 28 noon Eastern time. Warm request times exclude cold assets. Calls are sequential; repeated outputs may vary despite temperature zero. Provider/network variation and limited concurrent browser testing prevent causal timing claims. Safe fallback passes only if it meets the frozen task rubric. Failed, empty, incomplete and timed-out cases remain in the denominator. Exact citation pairs establish URL/label integrity, not semantic entailment.

| Reviewed run | Task correct | Answers with material unsupported assertions | Mean / median seconds |
| --- | ---: | ---: | ---: |
| First budget diagnostic, original 16 | 15/16 | 1/16 | 5.448 / 5.893 |
| First additional 12 | 7/12 | 1/12 | 5.665 / 6.040 |
| Pre-final accepted original 16 | 16/16 | 0/16 | 5.101 / 5.507 |
| Pre-final accepted additional 12 | 10/12 | 1/12 | 6.330 / 6.811 |
| Delivery original 16 | 16/16 | 0/16 | 5.360 / 5.488 |
| Delivery additional 12 | 11/12 | 1/12 | 5.707 / 5.947 |
| Final original regression | 16/16 | 0/16 | 5.119 / 5.761 |
| Final additional regression | 12/12 | 0/12 | 5.959 / 5.808 |

Initial additional failures: F02 lost Joyce Ho; F04 made a negative-expertise claim; F07 fallback lost schedule/room; F09 filtered the workshop away; F11 fallback omitted the requested connection. The later additional round retained F07 missing EST and F08 claiming two evidence sources from one URL. Those prompted the timezone/source guards. The next delivery run passed 16/16 and 11/12; F11 still incorrectly called neuronal dysfunction a shared interest of both Corbett and Liu. That failure is retained and prompted the per-person shared-topic check. All per-case reviews, exact answers and metrics are under `evaluation/quality-acceptance-2026-10-28/`.

Additional development runs `*-budget-final-live` and `*-budget-verified-live` remain under ignored `evaluation/runs/`. They were debugging rounds, not final acceptance. The `budget-verified` wrapper detected source changes on disk during its run and failed its hash assertion; it must not be represented as an unchanged-final-source acceptance. `budget-accepted` completed its unchanged-hash check. `budget-delivery` also completed its unchanged-hash check. The final `budget-handoff` run completed its unchanged-hash check. Final answers/reviews/metrics are `final-regression-*` and `final-additional-*` in the same evaluation folder. No earlier output was overwritten.

## Final acceptance details

- Final original set: mean 5.119s, median 5.761s, max 8.201s; 28/28 exact emitted citation pairs; 5/16 catalog fallback answers.
- Final additional set: mean 5.959s, median 5.808s, max 10.777s; 26/26 exact emitted citation pairs; 6/12 catalog fallback answers.
- No request errors or API timeout errors in these final runs. This does not guarantee future provider availability. Cancellation/outage behavior was tested separately with injected faults, including the real SDK over a mock stalled transport.
- Generated answers rejected after structured output validation are reflected in catalog fallback counts; model-invocation error counts alone do not count all draft rejections. Eleven of the twenty-eight final answers use catalog fallback, so do not describe the results as twenty-eight successful free-form model answers.
- Additional F07 still returns an extra clearly labeled Rigollet event along with the requested Rahul Singh schedule. Passing task completeness does not establish perfect search precision. Additional F08 redundantly mentions two catalog fields; it does not establish two independent sources. These presentation limits remain visible in the preserved answers.
- Read-only final local API health observation: status ok; catalog source json; 145 total records, 140 visible, 5 expired, 0 stale. Those counts change with time.
- Full tests: 368 passed, 1 skipped, 1 historical expected failure; frontend 14 passed, TypeScript and production build passed. The skipped live catalog check was separately enabled and passed. No whole-system accuracy is inferred from test counts.
- Configured-secret-value scan of public modified/untracked text found no configured secret matches; private configuration and ignored raw data were not staged. `git diff --check` passed.

## Remaining work and boundaries

- Independent teammate review and a newly frozen set that is not used to tune the code still remain necessary. No hallucination-free or overall-100%-accuracy claim is justified.
- Safe fallback answers are often longer and less natural than generated summaries. Narrow wording guards cannot cover all paraphrases; improving fluency must retain explicit uncertainty and evidence boundaries.
- Account login, actual second-device persistence and multi-account browser isolation were not tested in this session. They require the user's authenticated test sessions; no password or token is requested in chat.
- If the backend session disappears while a page stays open, a comparison can still require refresh/reopening the saved conversation. Refresh/restore was tested; seamless automatic retry after server restart is not implemented.
- A previously saved card can display its save button again after navigation even though My Space retains the saved record; button-state synchronization needs a separate focused UI fix.
- Production deployment, shared session storage/multiple workers, usage limits, source refresh and independent usability/accessibility review remain release work. Profile-driven recommendations, automatic reminders, external job scraping and admin publication UI remain product decisions.

## Recovery and reproducibility

Pre-existing tracked patch and untracked-file archive: `evaluation/runs/checkpoint-before-acceptance-2026-10-28/` (ignored). Do not reapply the old UI-sync stash. Private `.env` files are unchanged and not part of these backups.

The final-source manifest was checked once more after report generation. Final-source identity: `evaluation/quality-acceptance-2026-10-28/handoff-code-sha256.json`. Earlier accepted/delivery manifests remain for their respective versions. New suite freeze: `freeze.json`; installed runtime versions: `runtime.json`. Original suite/catalog hashes are checked for each report. No source edits are permitted during the final delivery run; documentation/report updates are separate.

Reproduce with a new, nonexistent output directory:

```bash
.venv/bin/python scripts/evaluate_new_quality.py --backend backend --suite evaluation/quality-new-2026-10-28/suite.json --output evaluation/runs/YOUR_NEW_REGRESSION_DIRECTORY --version YOUR_VERSION
.venv/bin/python scripts/evaluate_new_quality.py --backend backend --suite evaluation/quality-acceptance-2026-10-28/suite.json --output evaluation/runs/YOUR_NEW_ADDITIONAL_DIRECTORY --version YOUR_VERSION
```

These commands make billable real API requests. Keep original prompts, catalog, rubrics and old results. Do not add the ignored raw runs or private configuration wholesale to Git.
