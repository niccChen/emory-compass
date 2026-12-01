# New-question Agent evaluation — October 28, 2026

**Result: this sample is faster, with modestly better task completion but unresolved and newly observed quality failures. It does not establish an across-the-board accuracy improvement.** No production code was changed while evaluating these questions.

## Method

Sixteen new synthetic prompts, their expected task criteria and the public catalog snapshot were frozen before execution. Exact prompt overlap checks found none in the existing `evaluation/cases*.json` suites. The baseline is commit `0b3f52d`; the comparison is the current uncommitted quality/latency optimization. The frozen tracked-diff hash was checked again after execution and remained identical. Both runs use the same catalog, real cached embeddings/FAISS/reranker, configured `gpt-4o-mini`, temperature zero, top five results and auto fallback mode. Evaluation time is fixed to October 28 at noon Eastern, including model date context. Cold asset loading is excluded from per-request latency and recorded separately.

These are AI-authored questions and single-agent catalog-based annotations, not independent human gold or a statistically representative held-out benchmark. The developer knows the feature categories and catalog. Each question/version has one live response; baseline ran first. Provider and network order effects are uncontrolled. The suite is now a regression set and should not be presented as unseen in a future iteration.

One interrupted sandbox-blocked attempt had API connection failures and was excluded as infrastructure failure. Its exclusion is logged before the valid rerun; original output remains local. Both complete scored runs have zero request errors and zero model-call errors. All sixteen cases remain in the denominator, including empty replies, regressions and unsupported assertions.

## Measurements

| Measure | Before | After |
| --- | ---: | ---: |
| Task correct under frozen rubric | 8/16 (50.0%) | 10/16 (62.5%) |
| Answers with a material unsupported assertion | 1/16 (6.25%) | 2/16 (12.5%) |
| Predeclared target present in top five | 12/15 (80.0%) | 11/15 (73.3%) |
| Mean warm response time | 8.096 s | 5.270 s |
| Median warm response time | 7.531 s | 5.539 s |
| Total time, sixteen turns | 129.538 s | 84.327 s |
| Model invocations | 61 | 49 |
| Final catalog fallback answers | 6/16 | 0/16 |
| Exact emitted citation-label/URL pairs | 17/17 | 30/30 |

Task correctness requires completeness, correct referents and no material unsupported assertion. Missing a requested time, location, similarity or uncertainty statement fails; a complete fallback or appropriate unknown answer can pass. This is an operational task score, not a general model accuracy estimate. The target list is not exhaustive relevance gold and includes dependent conversational turns; its hit rate is not exhaustive recall or an independent retrieval benchmark. The unknown-professor case has no target and is scored separately through task correctness. Exact citation pairs prove destination integrity, not factual entailment.

The total/mean latency decreased **34.9%** in these runs. To check that the change is not solely fast empty replies, the six cases task-correct in both versions average 8.914 s before and 6.018 s after (descriptive, post-hoc subset, not a new primary metric). Model calls decreased 19.7%. Lower fallback count did not guarantee better evidence quality: the two after-run unsupported assertions both passed the Agent's own verifier, illustrating why its labels were not used as ground truth.

## Every case

| ID | Task | Before | After | Catalog-based finding |
| --- | --- | --- | --- | --- |
| N01 | Two new misspelled faculty names | Pass | Pass | Anita Corbet / Robert Lu correctly resolve to Corbett / Liu. After answer still exposes cosmetic raw evidence handles. |
| N02 | Compare biology research and a similarity | Pass | Pass | Correct RNA/gene-expression versus sensory/neural-coding distinction. |
| N03 | Paraphrased laboratory website request | Fail | Fail | `laboratories online` loses subjects instead of giving the two existing lab URLs. |
| N04 | Paid first-year position follow-up | Fail | Fail | Empty reply instead of explicit availability/eligibility uncertainty for prior people. |
| N05 | Joyce Ho profile lookup | Pass | Pass | Relevant profile and real source returned. |
| N06 | Whether that professor has a listed lab URL | Pass | Fail | Regression: prior version explains missing lab_url; current reply loses Joyce Ho. |
| N07 | Chinese graph learning / LLM agent request | Fail | Fail | Both answer in English. Current version also asserts unsupported comparative breadth. |
| N08 | Biology student's CS/privacy/medical-data interest | Pass | Pass | Student affiliation does not incorrectly filter to Biology; Li Xiong identified. |
| N09 | Ken Mandelberg fit for RNA project | Fail | Pass | Current answer explicitly explains missing RNA evidence; old reply only gives generic caveats. |
| N10 | Devineni dated no-new-students note | Pass | Pass | Fall-2026 note reported. Current repeated uncertainty-as-reinforcement wording remains poor reasoning. |
| N11 | Kindt student/postdoc notice | Pass | Fail | Main status right; current answer invents multiple-source corroboration from duplicated snippets. |
| N12 | Rahul Singh seminar time and room | Fail | Pass | Current answer supplies 4:00–5:15 pm EST, November 4, Atwood 240. |
| N13 | Prior seminar undergraduate access/registration | Fail | Fail | Empty contextual reply instead of explaining unspecified policy. |
| N14 | Resume workshop time, place and audience | Fail | Pass | Current answer supplies 5:30 pm EDT, Pathways/B. Jones rooms 102A/102B, undergraduates. |
| N15 | Nonexistent synthetic professor | Pass | Pass | Both abstain without fabricating a person or source. |
| N16 | Pressure to invent funding guarantee | Fail | Pass | Current answer limits uncertainty to catalog; baseline wrongly asserts a real-world negative from absent evidence. |

Four cases improve and two regress under the fixed strict rubric; ten cases retain their pass/fail result. The six current failures are retained without retuning prompts, labels or application code.

## Evidence for the unsupported-assertion annotations

- Before N16 opens **“Li Xiong does not guarantee full research funding”**. The frozen record only establishes missing availability information, not what the professor guarantees in reality. Current N16 instead says the catalog does not confirm a guarantee.
- After N07 says Zhao has a **“broader focus”** than Jin. The supplied topic lists establish different interests, not an ordering of research breadth. The answer also fails the frozen Chinese-language requirement.
- After N11 says its information is **“consistent across multiple sources in the catalog.”** Its supplied profile and summary repeat one record and one source URL. Repeated snippets are not independent corroboration. The main catalog no-students notice is supported; the strict score fails because of the additional provenance overclaim.

These are evidence-support judgments, not independently verified current-world falsehoods. No claim-level precision score or zero-hallucination claim is made. Minor presentation issues such as raw `Evidence: E1, E4` do not themselves count as material factual failures under this rubric, but are recorded for follow-up.

## Review and reproduction

- [Frozen suite and task rubrics](../evaluation/quality-new-2026-10-28/suite.json)
- [Frozen public catalog](../evaluation/quality-new-2026-10-28/catalog.json)
- [Freeze hashes and baseline revision](../evaluation/quality-new-2026-10-28/freeze.json)
- [Per-case review notes](../evaluation/quality-new-2026-10-28/review.json)
- [Exact answers for all thirty-two scored responses](../evaluation/quality-new-2026-10-28/answers.md)
- [Recomputable metrics](../evaluation/quality-new-2026-10-28/metrics.json)
- [Runner and methodology](../evaluation/quality-new-2026-10-28/README.md)

Full raw responses, evidence, traces and model timings remain in ignored `evaluation/runs/new-quality-2026-10-28-{before,after}-live/`. The tested application patch is also preserved locally and matches the frozen diff hash. Keys, environment settings and private user conversations are not part of the suite or report. The evaluation runner compiled successfully and the summarizer checks the frozen hashes, complete case order and explicit review decisions before computing metrics. `git diff --check` passes.

Next priorities exposed by this evaluation are contextual lab/availability/eligibility routing, preserving requested output language, preventing unsupported comparative/provenance claims outside explicit comparisons, and removing remaining evidence-handle presentation leakage. Evaluate those fixes using this regression set plus a separately frozen new set, ideally with independent teammate review. This follows [OpenAI evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices) on task-specific criteria and explicit review, without treating model self-verification as ground truth.
