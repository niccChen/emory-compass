# Compass Agent

The application exposes one Agent search pipeline. Explore is a catalog browser, not a separate experimental retrieval mode.

Catalog compatibility hashes sort by record ID and normalize event instants to UTC, so equivalent JSON and Postgres catalogs share assets. The manifest also stores a separate order-sensitive metadata hash: reordering metadata cannot silently associate FAISS vectors with the wrong people. Rebuild assets once after this update; older manifests without the metadata hash are rejected.

Saved conversations restore only public catalog IDs through `POST /api/search/restore`. Record descriptions and URLs are reloaded from the current catalog; expired or removed records cannot be injected through a stored snapshot. Private conversation JSON stays in the browser or in the signed-in user's Supabase rows.

| Stage | Implementation | Behavior |
| --- | --- | --- |
| Plan | `planner.py`, `llm_tools.py` | Classifies new search, follow-up, comparison, aspect filter, similar search and combination exploration; decomposes requests into independent requirements. Supports heuristic and structured LLM modes. |
| Recall | `persistent_index.py`, `embeddings.py` | A shared persistent FAISS `IndexFlatIP` index stores normalized 768-dimensional general text embeddings. New requests rank the whole exact index, apply structured filters, then keep the top `max(4k, 12)` eligible records. |
| Rerank | `reranker.py` | Min-max normalized `dense_score`, `bm25_score` and `field_lexical_score` feed a fitted `StandardScaler` + `LogisticRegression`, with `liblinear`, `C=4.0`, `max_iter=2000`, `random_state=0`. Candidates sort by positive-class probability. |
| Align | `evidence.py` | BM25 ranks title, summary, source excerpt and individual source passages for each requirement. The strongest passage becomes one row per requirement per result. Each row receives a heuristic or LLM support judgment. |
| Synthesise | `answering.py`, `llm_tools.py` | Selects two passages per result and sends up to eight 800-character snippets to a structured LLM. A heuristic answer uses excerpts and citations when selected or when a call fails in auto mode. |
| Verify | `verification.py`, `llm_tools.py` | Independently checks the generated answer against exactly the supplied snippets, with semantic LLM review or explicit lexical fallback. Citation and URL validation can override a positive review. |

## Domain Mapping

Record title, summary and source passages use field weights 0.15, 0.30 and 0.55. Faculty descriptions, event details and career resource text replace the previous domain's fields. Requirements preserve the user's requested topic, dates and qualification constraints. Unknown recruiting or eligibility information must remain unknown. Generic text embeddings and newly trained Emory relevance weights are required because old domain weights do not transfer automatically.

Segment BM25 uses positive IDF, `log(1 + (N - df + 0.5) / (df + 0.5))`, because a short faculty profile may contain only three segments. Without this boundary adjustment, matching prose can receive negative scores and lose to an unrelated title with score zero. Ties prefer original source passages. The candidate-level BM25 feature retains its original normalization and scoring configuration.

## State and Shared Data

Hard department filters are grounded in the student's requested search scope after planning; inferred departments, research-topic mentions and student affiliation do not silently narrow a fresh search. Referential link requests such as `Give me their lab websites` retain previous or selected subjects even when model planning disagrees. See [scope and context fixes](SCOPE_AND_CONTEXT_FIXES.md) for the current regression results.

Referential fact questions about openings, funding or attendance retain their subjects even when those facts are missing; explicit new searches and filters still use relevance checks. Lab navigation also recognizes laboratory/online paraphrases and a singular prior professor. Singular `that talk` resolves to the leading prior event; academic year phrases such as `first-year student` are not ordinal result selections. These rules protect known referents, not the truth of requested availability: missing facts remain unknown. Chinese requests have an explicit generation-language check and a Chinese catalog fallback; explicit English response requests take precedence. Narrow source/claim guards apply to generated suggestions as well as explicit comparisons, including duplicate-source corroboration, unsupported praise, negative expertise and relabeling generic faculty locations as offices or labs.

All sessions search the same persistent index and trained reranker. A session's working set remains separate, using an opaque random ID and a one-hour TTL. Explicit comparisons use 2–4 selected records in selection order, without a fresh recall or relevance gate. Their source-linked matrix shows catalog fields, shared topic labels and distinct listed topics; absence of a tag does not establish absence of expertise. Comparisons and empty refinements preserve the prior working set. Aspect filters operate within it. Similar search can use one selected reference, excludes that reference from its results, and searches beyond the working set. The `reuse_context` action preserves the previous ranking. Session state is currently in process memory; use one API worker for this deployment until shared session storage is introduced.

The API reads Supabase Postgres by default; `COMPASS_CATALOG_SOURCE=json` selects the bundled catalog for offline work. The same catalog, faculty profiles and sources are published with `scripts/load_supabase.py`. `source_passages` can hold original paragraph-level evidence. Changes to catalog content invalidate the index/reranker fingerprint; rebuild assets and restart the server together.

## Preparation and Modes

```bash
PYTHONPATH=backend .venv/bin/python -m app.agent.prepare_assets
PYTHONPATH=backend .venv/bin/python -m app.agent.prepare_assets --training-path path/to/reviewed_labels.json
```

Training JSON contains `label_provenance` and `cases`. Each case has `query`, `candidate_ids` and `relevant_ids`, with at least one positive and one negative. The bundled 12 cases are illustrative labels over six seed records, not human-study results or benchmark gold labels. No held-out performance is reported. Maintain query-disjoint train/evaluation sets when collecting real labels.

`COMPASS_LLM_MODE=auto` enables all LLM stages when `OPENAI_API_KEY` is configured; a failed stage adds a visible warning and uses its corresponding heuristic. `required` returns an error on a missing key or any failed LLM stage. `off` runs the same six-stage pipeline with heuristic planning, decomposition, synthesis and verification. These switches do not disable FAISS or the learned reranker. API responses include stage traces and verification modes so callers can distinguish semantic review from lexical checks.

OpenAI calls use strict JSON-schema structured output. Planning returns intent and explicit requirements together; decomposition reuses those requirements only for the same query. Planning can rewrite multilingual interests and abbreviations into a self-contained English retrieval query while preserving names and explicit constraints. Full-name and unambiguous surname matching protects named-professor searches from losing the requested people during dense recall. Evidence rows are reviewed together in one structured call with validated row identities, followed by separate answer generation and answer review. A normal fresh search now usually needs four model requests. Pure known-person lab navigation needs none; a mixed request about links and funding retains semantic review. Simple named comparisons can skip model planning/decomposition while preserving answer review.

Generated paragraphs select supplied evidence handles; server code attaches each handle's exact record-label/URL pair. The model cannot invent URLs or choose a label independently of its destination. The renderer displays readable record titles and links bare URLs only when they occur in the supplied evidence metadata. Structured catalog evidence includes department, organization, event times, location and audience. A narrow comparison guard rejects unsupported expertise rankings; it complements, rather than replaces, semantic verification. See [the quality and latency diagnostic](AGENT_QUALITY_LATENCY_2026-10-27.md) for measured behavior and remaining limits.

Run `make check-openai` after adding a backend-only `OPENAI_API_KEY` to `.env`. It makes one small real model request to check authentication, model access and structured output. `GET /api/ai/status` reports configuration only: `configured` does not establish connectivity or credit availability. Restart the API after changing `.env`. See [Search workspace and OpenAI setup](SEARCH_WORKSPACE.md).

Model and index files are trusted local artifacts. Do not load joblib model files from user uploads or untrusted sources. Artifact generation runs as an explicit preparation command rather than downloading models or training in a request handler.

After an OpenAI connection/timeout failure, the request's LLM tool stops sending later stage calls; a new question creates a fresh tool and can retry. Required mode still fails on the first error; auto mode falls back with stage warnings. Empty searches caused by the outage are presented as temporarily unavailable, not definitive catalog absence. SDK retries are disabled. Each stage uses cancellable async I/O bounded by `COMPASS_LLM_TIMEOUT` (default 30 seconds) and the remaining `COMPASS_LLM_REQUEST_TIMEOUT` budget (default 45 seconds shared from the first model call). A fresh async transport is closed after each stage, avoiding reuse across closed event loops. Local asset loading/retrieval and cleanup are outside the model wait budget. See [follow-up regression results](AGENT_FOLLOWUP_FIXES_2026-10-28.md), including retained timeout failures and final-code test coverage.

The agent defaults `OMP_NUM_THREADS` to 1 before loading FAISS and PyTorch. This avoids an observed native-thread crash on macOS and bounds CPU usage. Override this process environment variable only after testing the deployment's native libraries.

## Tests and Limits

Automated tests exercise real FAISS persistence and sklearn training with a deterministic encoder test double; LLM wiring tests use a mock to avoid spending API credits. Run an actual embedding-model smoke test with the preparation command. Live LLM testing requires an API key. Token overlap is not semantic entailment, and an LLM verifier can still make mistakes.

Structured type/department/upcoming filters apply before the recall pool is truncated, so a filter cannot empty the pool merely because matching records ranked below the unfiltered top `max(4k, 12)`. Ranking the whole index is cheap with an exact `IndexFlatIP` at catalog scale; revisit this if the catalog grows to an approximate index. Precise calendar windows and experience requirements currently appear in the alignment checks rather than a full temporal/eligibility rules engine. A `max(4k, 12)` pool can still omit relevant records for broad, unfiltered queries. The catalog has limited source coverage; sources and dates still need human inspection.
