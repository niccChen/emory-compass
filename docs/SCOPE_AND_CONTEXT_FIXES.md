# Department scope and link follow-ups — October 27, 2026

## Department scope

After planning, the pipeline derives hard department restrictions from the student's original request. Model-inferred departments cannot narrow the catalog or appear as a restricted scope in recovery suggestions. Explicit requests such as `Find CS professors` and `Who in DDS studies language change?` remain constrained. A student's own major and research phrases such as `cell biology` or `molecular biology` do not impose a department restriction. Inferred department wording absent from the request is also removed from the model's retrieval rewrite.

## Referential navigation

`Give me their lab websites.` and similar link requests reuse the previous people and preserve their order. This also applies to the active selected pair after a comparison and to positions such as the second result. A deterministic guard enforces this route if model planning incorrectly chooses a new search. New subject searches, comparisons and substantive filters retain their own routing. Lab destinations come from the catalog's `lab_url`; missing destinations are disclosed rather than replaced by profile URLs.

## Validation

- Backend: 269 passed, 1 skipped, 1 historical expected failure.
- Added 31 regressions covering inferred/missing/wrong department plans, explicit department requests, topic versus department distinctions, pronoun navigation, selected and positional subjects, and genuine topic switches.
- Re-ran the unchanged 12-case context suite with real cached embeddings, FAISS and the production reranker in `llm_mode=off`. Routing and task checks passed 12/12, including C05, previously reported as failing in the October 21 merge report. The C05 answer preserves Youngjoong Kwon and returns the recorded lab URL with its source citation.
- New raw artifacts are in the ignored directory `evaluation/runs/scope-navigation-2026-10-27-01/`, including `results.json`, `report.md` and `context-checks.json`. Historical suites, expected answers and scoring logic were not changed.
- Incorrect LLM plans are covered with offline doubles. This run makes no live OpenAI calls and does not claim independent factual review, general retrieval accuracy or a hallucination rate.
