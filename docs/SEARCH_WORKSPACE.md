# Search workspace and OpenAI setup

## Connect OpenAI

In the repository root `.env`:

```dotenv
OPENAI_API_KEY=your_private_key
OPENAI_MODEL=gpt-4o-mini
COMPASS_LLM_MODE=auto
```

Keep the key in this ignored backend file, never in `frontend/.env.local` or a `NEXT_PUBLIC_` variable. The existing model remains configurable; a different model must support strict structured outputs.

```bash
make check-openai
make api
```

The check makes one small real request and prints a success only after the model returns valid structured output. It reports missing keys, authentication, quota, connection and model errors without printing credentials. Restart the backend after editing `.env`. With `auto`, errors fall back visibly to local heuristics. Use `required` when validating the complete live LLM flow, so failures cannot silently substitute heuristic results. `off` explicitly disables OpenAI.

The frontend can read `/api/ai/status` without a catalog connection. This is configuration status, not a live connectivity test. Live API checks and the sixteen-case diagnostic have been run; see `AGENT_FOLLOWUP_FIXES_2026-10-28.md`. Availability must still be verified for each test session.

Structured output follows the [official OpenAI documentation](https://developers.openai.com/api/docs/guides/structured-outputs). The model handles turn planning, query rewriting, requirement decomposition, batch evidence review, grounded generation and final answer review. FAISS and the existing trained reranker continue to retrieve the catalog.

## Try the workflow

1. Open `/ask` and search for `Eugene Agichtein and Jinho Choi` or a research interest.
2. Select 2–4 current result cards and choose **Compare selected**. The table shows department, research summary, listed topics and source details. Shared tags and distinct listed tags are catalog comparisons, not claims of exclusive expertise or recruiting availability.
3. Select one card and choose **Find similar**, or use **Refine results** with another criterion. Typed follow-ups also remain available.
4. Earlier questions and answers remain visible. The browser tab retains a bounded conversation on refresh. **New conversation** saves the previous conversation and starts a separate workspace. Conversation history supports reopening and reversible archiving; guest history stays in this browser and signed-in history uses private Supabase rows. Reopening a conversation restores current catalog IDs through `/api/search/restore`, so follow-ups work after an API restart.

The homepage offers a handoff to the full workspace with its conversation. Current selection is validated by the backend; foreign IDs and expired sessions receive actionable errors. A comparison retains the original result set, and an empty refinement keeps the previous results available. Server sessions expire after one hour and disappear when the API restarts. Reopening saved history restores available current catalog IDs into a new server session; removed or expired catalog entries cannot be restored. Old answer text remains historical.

## Professor names and clarification

Faculty identity matching runs against the active catalog before model planning or asset loading. It normalizes accents, punctuation and middle initials. A close, unambiguous full-name typo can be corrected automatically: `Find Eugene Agichtein and Jinho D. Cho` finds both people and displays the `Cho` → `Choi` correction. Missing, extra, substituted and transposed letters are supported within conservative edit limits; this is not unrestricted guessing.

When multiple records fit, the response includes `needs_clarification`, the original `name_resolution_query`, and structured `name_resolutions` with catalog-backed candidates. Both chat surfaces show names, departments, official-profile links and selection buttons. The student can choose a candidate or reply with a candidate's full name. The server retains the original query, operation, previous results and partial choices, so a clarification for one name does not discard another person or turn an original comparison into a separate search. Unknown second names in explicit named lists are surfaced rather than silently dropped.

Clients submit `name_choices` as a mention-ID → record-ID map. Only candidates in that session's pending clarification are accepted; foreign IDs, expired sessions and stale choices are rejected. Starting a new search cancels the pending request. Clarification preserves previous result cards, and historical candidate buttons are disabled. No database migration or index rebuild is required. Identity correction works without an OpenAI call; generated research claims still follow the existing evidence pipeline. Ambiguous surnames, heavily misspelled names and people outside the catalog may require a fuller name or a new search.

## Empty results and search notes

An empty search means no direct match was found in the current curated catalog, not that the research or opportunity does not exist. The response can include `suggested_searches` with explicit broader queries and explanations. For example, a `cell wall` search can offer cell biology or molecular biology when those phrases occur in eligible catalog records. Related-topic suggestions preserve the requested department/type scope; browsing removes the topic condition. If upcoming events are unavailable, ongoing career resources may be offered explicitly as a different starting point. These suggestions do not weaken the relevance gate or automatically promote partial matches into results.

Both chat surfaces show next-search buttons and an Explore link. A button submits `action=new_search`, which searches the full eligible catalog even if the previous working set is empty or was narrowed by a refinement. Previous conversation turns remain visible. Empty refinements retain earlier result cards and explain that scope.

The illustrative-reranker warning and detailed stage messages remain available in a closed **Search details** disclosure. The main answer instead uses a short coverage note and, when applicable, a plain-language notice that some AI checks were unavailable. Errors affecting the request remain visible. Empty answers do not offer an evidence-check disclosure when no evidence exists.

## Verification

`make check` runs backend tests, frontend storage tests, frontend type checking and the production build. Tests cover typo corrections, independent resolution of multiple people, ambiguous candidates, typed clarification, partial choices, unknown second names, stale/foreign choices, selection boundaries, named retrieval, comparisons, contextual follow-ups, batched model responses, strict output/refusal handling and safe configuration status. They use offline model doubles. `make check-openai` separately checks live OpenAI access; it does not certify search accuracy. A sixteen-case live diagnostic and subsequent regression runs are recorded in `AGENT_FOLLOWUP_FIXES_2026-10-28.md`. Those questions are now used for debugging; independent review and fresh questions remain necessary.

## Features awaiting product decisions

These are proposals, not part of this change:

| Feature | Current state | Suggested priority |
| --- | --- | --- |
| Admin review and publication page | Original scope; currently manual JSON review plus scripts | High |
| Independent search/comparison evaluation | Live diagnostic exists; independent reviewed labels remain needed | High |
| Profile-driven recommendations | Profile editor exists; interests do not automatically filter or rank results | Product decision |
| Calendar export and reminders | Deadline sorting and task management exist; export/reminders remain proposals | Product decision |
| Source-grounded professor outreach drafts | Optional new feature, editable drafts only | Low |

Maintenance/release work also remains: maintain current events (four reviewed future events were added October 27, 2026), broaden live Supabase persistence coverage across devices, run usability/accessibility checks, configure verified email before public registration, and deploy with appropriate API access and usage limits. Cloud saves, statuses, notes, deadlines, lifecycle filtering and daily link-check configuration already exist.

## Model wait budget

`COMPASS_LLM_TIMEOUT` bounds one model stage (default 30 seconds); `COMPASS_LLM_REQUEST_TIMEOUT` shares a wall-clock budget across model stages in one question (default 45 seconds, starting at the first remote stage). SDK retries are disabled. The smaller remaining budget cancels async model I/O and closes its transport. Later stages use catalog fallbacks in auto mode, while required mode returns an error. Local asset loading, retrieval, transport cleanup and response rendering are outside the model wait guarantee. Existing model and private environment files are preserved.
