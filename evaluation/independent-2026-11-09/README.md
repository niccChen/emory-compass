# Independent evaluation, 2026-11-09 (Sprint 7)

Twelve student questions and their rubric were written and frozen (freeze.json) before the first run, against the refreshed 152-record catalog. Seven use records added in Sprint 7.

Run: gpt-4o-mini, mode auto, evaluation time 2026-11-10 10:00 ET, on Peter's Mac. Raw output stays in the ignored evaluation/runs/independent-2026-11-09/results.json.

Review: each answer was checked against the frozen catalog by the assistant, then given a human pass/fail by Peter. Result 9 / 12 pass; mean 5.2 s per answer; 41 model calls.

Misses: I03/I04 searched academic events only while the master's info session is stored as a career event; I10 attached Emory's citation to general advice. I01 passed with a note (an extra "register" line). These are Sprint 8 fixes. Once used for fixes, this suite becomes regression, not a fresh estimate.

## Sprint 8 re-tests (2026-11-17)

Same frozen questions and catalog, after fixing the misses. These are regression checks, not fresh accuracy estimates.

| Run | Agent | Result | Mean time |
|---|---|---|---|
| 2026-11-09 | Sprint 7 | 9 pass, 3 fail (I03, I04, I10) | 5.2 s |
| retest | + event types, no uncited advice | 10 pass, I01 borderline, I04 fail | 6.3 s |
| retest3 | + follow-up "it" fix | 11 pass, I01 borderline | 5.5 s |
| retest4 (Sprint 9, 2026-11-20) | + Who can attend line | 12 pass | 4.7 s |

I01 still leaves out that the SMBC workshop is invite-only. Answers and verdicts: answers-retest.md, answers-retest3.md. An extra run on the pre-fix code (retest2-before-followup-fix) passed I04 by chance, which shows run-to-run variation. A run with an expired OpenAI key (retest-openai-auth-failed) used the fallback mode and is not a result.


## Sprint 9 re-test (2026-11-20)

The Who can attend line now states I01's invite-only limit. 12 of 12 pass on human review; answers and verdicts in answers-retest4.md. One wording issue found in I03, a registration-only limit labeled Who can attend, is now labeled Registration. Assets for this run were rebuilt for the frozen catalog with COMPASS_CATALOG_SOURCE=json and COMPASS_CATALOG_PATH set directly (make assets reads .env, which overrides them).
