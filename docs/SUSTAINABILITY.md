# Sustainability

This document records how Emory Compass was built to last and to use resources responsibly, and what a future
team needs to keep it running. It follows the five dimensions of software sustainability from the Karlskrona
Manifesto for Sustainability Design: **environmental, technical, economic, social and individual**. Each claim
points to the code, data or measurement it rests on, and the limits section lists what we have not done.

## Summary

| Dimension | Main choices | Evidence |
|---|---|---|
| Environmental | Fewer and smaller LLM calls, an optional no-LLM mode, embeddings computed once, CPU-only hosting that sleeps when idle, no crawling | [Agent latency study](AGENT_QUALITY_LATENCY_2026-10-27.md): 30 → 19 model calls for the same 7-turn session |
| Technical | 500+ automated tests in CI, a reproducible container, a source registry with re-check intervals, documented setup and data flow | `.github/workflows/`, `tests/`, `frontend/tests/`, [Dockerfile](../Dockerfile), [SOURCE_REGISTRY.csv](SOURCE_REGISTRY.csv) |
| Economic | Runs entirely on free tiers; the only variable cost (OpenAI) is optional and capped | [DEPLOYMENT.md](DEPLOYMENT.md) |
| Social | Answers bound to official sources, honest "no match" replies, eligibility labels, privacy by default, accessible UI | `backend/app/agent/verification.py`, `frontend/lib/eligibility.ts`, `supabase/migrations/` |
| Individual | Students control every reminder, can unsubscribe in one click, and stay in charge of their own decisions | [MESSAGE_CENTER.md](MESSAGE_CENTER.md), [UNSUBSCRIBE.md](UNSUBSCRIBE.md) |

## Environmental

Most of the energy a chatbot uses goes to model inference, so we designed to call models less often and to use
small ones.

- **Fewer LLM calls.** The agent combines planning steps and handles deterministic work, such as returning lab
  links that are already in the catalog, in code instead of asking a model. In our measured 7-turn session
  (cold start excluded), model calls dropped from **30 to 19** and total time from **72.8 s to 36.4 s**, with the
  same results returned. One turn ("Give me their lab websites") went from 4 calls to none. Details and caveats:
  [AGENT_QUALITY_LATENCY_2026-10-27.md](AGENT_QUALITY_LATENCY_2026-10-27.md).
- **A small model by default.** The default is `gpt-4o-mini` (`backend/app/settings.py`), a small model that is
  enough for planning, grounded answers and evidence review.
- **A no-LLM mode.** `COMPASS_LLM_MODE=off` runs the whole app on local retrieval, the reranker and heuristic
  answer stages, with no external model calls. `auto` falls back to this path when OpenAI is unavailable.
- **Embeddings once, not per request.** Catalog embeddings and the FAISS index are built once (`make assets`, or
  at image build time) and stored. A request only embeds the student's question. The encoder is loaded once per
  process (`lru_cache` in `backend/app/agent/embeddings.py`).
- **Lean hosting.** The API image uses CPU-only PyTorch (no GPU, about 2 GB smaller than the default build). The
  free Hugging Face Space sleeps after 48 hours without traffic instead of running idle.
- **Polite, minimal data collection.** We never crawl. Event ingestion follows at most one hop from a registered
  page, caps each run at 20 detail pages, waits between requests and refuses pages over 4 MB
  (`scripts/build_events.py`). Link checks visit a source only when its re-check interval has passed
  (`scripts/check_links.py`), not every source every day.
- **Batched email.** All of one student's messages of one kind go out in a single email from one daily run, and
  each reminder is sent once (`email_reminder_deliveries` prevents duplicates). See
  [EMAIL_REMINDERS.md](EMAIL_REMINDERS.md).

## Technical

Technical sustainability means the next team can understand, run, change and trust the system.

- **Tests and CI.** 443 backend tests (`tests/`) and 74 frontend tests (`frontend/tests/`) cover retrieval,
  evidence checks, conversation state, planner logic, reminders, eligibility and catalog-source rules. GitHub
  Actions runs them on every push, plus a typecheck and production build. The **API image** workflow builds the
  deployable container and runs a search against it.
- **Reproducible builds.** Python and Node dependencies are pinned (`backend/requirements.txt`,
  `frontend/package-lock.json`). The [Dockerfile](../Dockerfile) rebuilds the exact API, with the search index
  generated from the committed catalog, so the deployed index always matches the catalog.
- **Data that explains itself.** Every catalog record carries its source URL, a quoted excerpt and a verification
  date. [SOURCE_REGISTRY.csv](SOURCE_REGISTRY.csv) lists each official entry point with a re-check interval, and
  `make sources` refuses to publish a record whose source is not registered.
- **Safe database changes.** All schema changes are numbered SQL migrations in `supabase/migrations/`, with
  SQL tests for the message center, test email and unsubscribe functions in `tests/sql/`.
- **Documentation.** Setup, data curation, agent architecture, each feature, evaluations and deployment each have
  their own guide; the [README](../README.md) links them all.

## Economic

- **Free to run.** Vercel Hobby, a free Hugging Face Docker Space, Supabase Free, GitHub Actions and Resend's
  free tier cover the whole system. See [DEPLOYMENT.md](DEPLOYMENT.md).
- **The one variable cost is optional.** OpenAI usage only happens when a key is configured. The deployment guide
  recommends a monthly budget cap and documents `COMPASS_LLM_MODE=off` as a zero-cost fallback.
- **No vendor lock-in for core features.** Retrieval runs on open-source components (sentence-transformers,
  FAISS, scikit-learn). The LLM layer is behind one module and a mode switch.

## Social

- **Trustworthy answers.** Answers are built from catalog passages, every claim links to its official source, and
  answers are checked against the evidence before they are shown (`backend/app/agent/verification.py`). When
  nothing matches, Compass says so instead of guessing. The interface reminds students that the catalog is
  partial and that the original page is the authority.
- **Fair access to information.** The catalog brings together opportunities scattered across department sites,
  which helps students without an insider network. **Who can attend**, **Invite-only** and **Registration
  required** labels (`frontend/lib/eligibility.ts`, mirrored in `backend/app/agent/eligibility.py`) prevent
  students from investing time in events they cannot join.
- **Clear limits.** Compass does not claim that a professor is recruiting, does not scrape private Handshake
  listings, and never applies or sends messages on a student's behalf ([PROJECT_PROPOSAL.md](PROJECT_PROPOSAL.md)).
- **Privacy by default.** Guests' data stays in their browser. Signed-in data is protected by row-level security
  so each student can only read their own records; accounts are limited to `@emory.edu` addresses. Secrets stay on
  the server; only public configuration reaches the browser.
- **Accessibility.** Interactive elements carry labels for screen readers, the layout works down to phone width
  without horizontal scrolling, and animations respect the operating system's *reduce motion* setting
  (`prefers-reduced-motion` in `frontend/app/globals.css`). Chat input works from the keyboard (Enter to send,
  Shift+Enter for a new line, and input-method composition is respected for students typing in Chinese, Japanese
  or Korean).

## Individual

- **Students choose what reaches them.** Each message type can be switched on or off separately for My Space and
  for email, and reminder lead times are the student's choice ([MESSAGE_CENTER.md](MESSAGE_CENTER.md)).
- **Easy to stop.** Every email has a signed one-click unsubscribe link that needs no sign-in, plus standard
  `List-Unsubscribe` headers ([UNSUBSCRIBE.md](UNSUBSCRIBE.md)). Opening the link alone changes nothing, so email
  scanners cannot unsubscribe anyone by accident.
- **Support, not replacement.** Compass points students to advisors, CPD and the original sources. It helps them
  plan; decisions stay with them.

## Handoff: keeping Compass alive

A future team, or the current one after the semester, needs to do the following.

| How often | Task | How |
|---|---|---|
| Every push | Keep CI green | GitHub Actions; run `make check` locally first |
| Weekly during term | Review the daily link-check report and fix broken sources | **Source link checks** workflow; [LINK_CHECKS.md](LINK_CHECKS.md) |
| Each re-check interval (7–45 days per source) | Re-verify due sources, update records, then publish | [DATA_GUIDE.md](DATA_GUIDE.md); `make sources test`, `make load`, push to `main` |
| Each semester | Add new events and faculty; remove departed faculty | `make faculty DEPT=…`, event ingestion ([EVENT_INGESTION.md](EVENT_INGESTION.md)) |
| Each semester | Rotate secrets (OpenAI, Resend, cron and unsubscribe secrets) and review the OpenAI budget cap | Supabase Edge Function secrets, Hugging Face Space secrets |
| When handing over | Transfer the GitHub repository, Vercel project, Hugging Face Space, Supabase project and the `emorycompass.com` domain to the new owners | Each service's ownership settings |

If nobody maintains the catalog, its records will gradually be marked **Needs re-verification**, and expired
events disappear on their own. Compass then degrades into a clearly labeled, possibly outdated directory rather
than silently giving wrong dates.

## Limits and next steps

- We have not measured energy use or carbon emissions directly. The call counts above are a proxy, from one
  measured session, not a benchmark.
- The reranker is trained on a small set of illustrative labels; more reviewed labels would improve relevance
  without extra runtime cost.
- We have not run a formal accessibility audit (for example with a screen reader across all pages) or a load
  test.
- A free Space cold start after a long idle period takes 1–2 minutes; a paid always-on instance would remove that
  at a cost.
