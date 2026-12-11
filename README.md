<p align="center">
  <img src="docs/assets/emory-compass-homepage.png" alt="Emory Compass homepage with resource navigation and the Compass chatbot." width="100%">
</p>

<div align="center">

**Navigate Emory’s academic and career opportunities—with a chatbot that keeps the sources in view.**

### [▶ Try it live at emorycompass.com](https://emorycompass.com)

No installation needed: open the link on a laptop or phone. Sign in with an `@emory.edu` address to save a plan and get reminders.

![Next.js](https://img.shields.io/badge/Next.js-interface-10294f?style=flat-square&logo=nextdotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-547b6a?style=flat-square&logo=fastapi&logoColor=white)
![FAISS](https://img.shields.io/badge/FAISS-semantic_search-a08c4c?style=flat-square)
![Supabase](https://img.shields.io/badge/Supabase-personal_plans-547b6a?style=flat-square&logo=supabase&logoColor=white)

[Explore the product](#one-compass-three-ways-forward) · [Meet the chatbot](#ask-compass-a-chatbot-for-finding-your-next-step) · [User guide](docs/USER_GUIDE.md) · [Run locally](#run-locally) · [Deploy](docs/DEPLOYMENT.md) · [How it works](#how-it-works) · [Results](#results) · [Developer guide](docs/DATA_GUIDE.md)

</div>

## One compass, three ways forward

Emory resources live across department sites, faculty pages, event calendars, and career programs. **Emory Compass brings a curated selection into one place** so students can navigate opportunities, ask questions in natural language, and keep track of what to do next.

| **01 · Explore** | **02 · Ask Compass** | **03 · My Space** |
|---|---|---|
| Browse and search faculty research, academic events, career events, and internship resources. | Use the chatbot to describe an interest, refine a search, compare results, and inspect supporting passages. | Save people and opportunities, track deadlines and tasks, and get reminders in the site or by email. |
| Topic search, resource-type filters, and "Who can attend" labels | Context-aware follow-ups and linked evidence | Tasks, notes, a profile, and a message center |

New here? The [User guide](docs/USER_GUIDE.md) walks through each page in a few minutes.

## Navigate the opportunities

**Start with an interest—not a list of tabs.** Explore gives students a searchable catalog with categories for research, academic events, career events, and internship resources. Faculty cards connect research interests with department information and original profile or lab links.

Every record carries its source and verification date. Past events are hidden; resources that need another review remain visible with a freshness notice. Event cards show **Who can attend** when the source lists an audience, with **Invite-only** and **Registration required** labels where they apply. The catalog is curated and partial, not a complete inventory of everything available at Emory.

## Ask Compass: a chatbot for finding your next step

**Ask in your own words, then keep the conversation going.** The chatbot retrieves from the same catalog that powers Explore, relates your requirements to supporting passages, and builds an answer with source links.

### Example prompts to try

> Find Computer Science professors working on natural language processing.

> Where should I look for internships through Emory?

> Compare these results by research area.

A follow-up can refine or compare the current working set instead of starting again. Similar-search and combination requests can use prior results to shape a new search. Responses expose supporting passages, evidence-check status, and a stage trace so the retrieval and answer can be inspected.

The Ask workspace keeps the conversation visible and offers **Compare selected**, **Find similar**, and **Refine results** actions. Select 2–4 result cards for a source-linked comparison, or select one to find related professors. See [workspace and OpenAI setup](docs/SEARCH_WORKSPACE.md).

The chatbot searches the **stored catalog**, not the live web. With `OPENAI_API_KEY` configured, GPT-6 Luna handles planning, synthesis, and semantic evidence review. Without a key, the default auto mode visibly falls back to heuristic stages. Both paths retain the shared FAISS index and learned reranker.

## Turn discovery into a plan: My Space

A useful result should not disappear when the conversation ends. **My Space** (`/plan`) keeps everything a student is working toward in one place:

- **Overview:** saved opportunities, tasks, what is due in the next 7 days, and the next deadlines on the horizon. Saved events that already happened are marked *Past*.
- **Saved opportunities:** status (*interested*, *preparing*, *contacted*, *applied*, and more), a personal deadline, notes, and dated tasks. Students can also add external internship links with an organization and deadline.
- **My tasks:** every task across saved items, ordered by deadline.
- **My profile:** name, major or program, graduation year, and optional interests, plus reminder and message settings.

**Reminders and the message center.** Students pick in-site reminders, email reminders, or both, and how far ahead (30, 14, 7, 3 or 1 days, or a custom time). The message center turns each kind of message on or off for My Space and email separately: deadline reminders, overdue alerts, a daily summary, new catalog matches for the student's major or interests, and changes to saved events. A scheduled Supabase Edge Function sends the emails, and every email has a one-click unsubscribe link. See [Email reminders](docs/EMAIL_REMINDERS.md), [Message center](docs/MESSAGE_CENTER.md) and [Unsubscribe](docs/UNSUBSCRIBE.md).

**Accounts.** Signing in with an Emory email keeps plans, conversations and settings in private Supabase storage protected by row-level security. Without signing in, everything stays in the browser, and a guest's conversations can be moved into the account after sign-in. Ask Compass saves separate conversations, supports switching and reversible archiving, and restores the catalog context when a conversation is reopened.

## How it works

### System architecture

<p align="center">
  <img src="docs/assets/architecture-system.svg" alt="System architecture: the student's browser loads the Next.js website on Vercel, which calls the FastAPI service on Hugging Face for search and Supabase for sign-in and saved plans. The API optionally calls OpenAI; Supabase Edge Functions send reminder emails through Resend." width="100%">
</p>

Compass has three parts, each on a free tier. The **website** (Next.js on Vercel) never holds a secret or calls OpenAI: it asks our **API** (FastAPI in a Docker image on a Hugging Face Space) to search, and talks to **Supabase** directly for sign-in and saved plans, where row-level security lets each student read only their own rows and only `@emory.edu` addresses can register. A daily cron runs Supabase Edge Functions that send reminder emails through Resend, each with a one-click unsubscribe link.

| Layer | Technologies | Why |
|---|---|---|
| Website | Next.js 16, React 19, TypeScript | One framework for pages and routing; Vercel redeploys every push to `main` |
| API | Python 3.12, FastAPI, Docker | Python has the ML libraries; the free Space has 16 GB, enough for the embedding model |
| Search | sentence-transformers `all-mpnet-base-v2`, FAISS, scikit-learn | Open-source, CPU-only, index built once and baked into the image |
| Answers | OpenAI GPT-6 Luna, optional | Clearer answers; every stage still works with it off |
| Data and email | Supabase Postgres, Auth, Edge Functions; Resend | Hosted database, sign-in and scheduled email without our own server |

### Agent architecture

<p align="center">
  <img src="docs/assets/architecture-agent.svg" alt="Agent pipeline: a question and the session working set go through six stages: Plan, Recall, Rerank, Align, Synthesise and Verify, then return an answer with citations, ranked records and a stage trace. A FAISS index and reranker are built offline; OpenAI optionally powers stages 1, 4, 5 and 6, each with a heuristic fallback." width="100%">
</p>

Ask Compass is a six-stage retrieval-augmented pipeline (`backend/app/agent/pipeline.py`). Every stage runs with or without a language model, and each response carries a trace of which mode each stage used.

| Stage | Code | What it does |
|---|---|---|
| **1 · Plan** | `planner.py` | Classifies the turn (new search, follow-up, compare, filter, find similar), resolves "the second one", and splits the request into separate requirements |
| **2 · Recall** | `persistent_index.py` | Exact FAISS inner-product search over normalized 768-d embeddings; department, type and date filters apply *before* the pool is cut to max(4k, 12) |
| **3 · Rerank** | `reranker.py` | Dense similarity, BM25 and a field-weighted keyword score feed a `StandardScaler` + `LogisticRegression` model; keeps the top k |
| **4 · Align** | `evidence.py` | BM25 over each record's source passages picks the strongest passage per requirement (source text weighted 0.55, summary 0.30, title 0.15) |
| **5 · Synthesise** | `answering.py` | At most eight 800-character snippets go to the model, which may only cite evidence *handles*; the server attaches the real title and URL, so it cannot invent a link |
| **6 · Verify** | `verification.py` | Checks the answer against exactly those snippets and validates every citation and URL; a failed check overrides a positive model review |

Each session keeps a one-hour **working set**, so follow-ups can filter or compare 2–4 selected results without a fresh search. Model calls use strict JSON-schema output, 30 seconds per stage and 45 seconds per question; in the default `auto` mode a failed stage falls back to its heuristic with a visible warning. `make assets` (also run in the Docker build) tags the index and reranker with a hash of the catalog, so the API refuses to start on mismatched data. Details: [Agent Architecture](docs/AGENT_ARCHITECTURE.md).

## Results

| 449 | 78 | 11 / 12 | 30 → 19 | 10 / 10 |
|:---:|:---:|:---:|:---:|:---:|
| backend tests | frontend tests | test queries with the right record in the top 5 (Sprint 4) | model calls in a 7-turn session | AI-simulated testers who finished every task |

All tests run in GitHub Actions on every push, together with a type check, a production build and a smoke test of the Docker image; a separate workflow checks source links daily.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-agent-efficiency-dark.svg">
  <img src="docs/assets/chart-agent-efficiency-light.svg" alt="Bar chart of a fixed 7-turn session. Model calls per turn fell from 30 to 19 in total and time from 72.8 to 36.4 seconds, with identical results; asking for known professors' lab websites went from 4 calls and 11 seconds to none." width="100%">
</picture>

**Agent efficiency.** We merged planning and requirement extraction into one structured call and answered deterministic requests, such as lab links already in the catalog, in code. On the same seven questions the results were identical, while model calls fell from 30 to 19 and total time roughly halved. This was one measured session, not a benchmark ([report](docs/AGENT_QUALITY_LATENCY_2026-10-27.md)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/chart-usability-dark.svg">
  <img src="docs/assets/chart-usability-light.svg" alt="Stacked bar chart of six usability tasks with 10 AI-simulated testers. Every tester finished every task; two needed a hint on setting a reminder 5 days before and one on turning off an email. After fixes, median times fell from 79 to 51 seconds and 22 to 18 seconds." width="100%">
</picture>

**Usability.** In Sprint 10 we ran our six-task test with 10 AI-simulated testers (these are not real students, and we label them that way everywhere). Every task was finished by every tester; the three hints pointed to two problems, a **Save profile** button that was out of sight and unclear message-center columns. We fixed both and re-ran the affected tasks: no one needed help, and median times dropped ([report](docs/AI_TESTING.md)).

<details>
<summary>Data behind the charts</summary>

| Turn | Calls before | Calls after | Seconds before | Seconds after |
|---|---:|---:|---:|---:|
| Student interested in ML: who to talk to | 5 | 4 | 15.8 | 9.9 |
| CS professors working on ML | 5 | 4 | 11.8 | 8.0 |
| Find two named professors | 4 | 3 | 6.7 | 4.7 |
| Compare them | 5 | 3 | 16.6 | 5.0 |
| Give me their lab websites | 4 | 0 | 11.0 | 0.0 |
| Which is recruiting and guarantees funding | 5 | 4 | 7.2 | 6.0 |
| Professors studying cell walls | 2 | 1 | 3.7 | 2.8 |
| **Total** | **30** | **19** | **72.8** | **36.4** |

| Task | Unaided | Needed a hint | Median time |
|---|---:|---:|---|
| T1 Create an account | 10 | 0 | 100 s |
| T2 Find and save an event | 10 | 0 | 39 s |
| T3 Add a next step | 10 | 0 | 45 s |
| T4 Remind me 5 days before | 8 | 2 | 79 s → 51 s after the fix |
| T5 Turn off one email | 9 | 1 | 22 s → 18 s after the fix |
| T6 Ask about an event | 10 | 0 | 39 s |

</details>

Retrieval currently uses illustrative training labels, so these numbers describe our test sets, not general accuracy. See [Agent Architecture](docs/AGENT_ARCHITECTURE.md) for evaluation limits.

## Run locally

Use **Python 3.10 to 3.12** (the pinned numpy 1.26 has no Python 3.13 wheels), **Node.js 20.9+**, and npm.

```bash
git clone https://github.com/niccChen/emory-compass.git
cd emory-compass
cp .env.example .env
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

### Start with the bundled catalog

In the root `.env`, set:

```dotenv
COMPASS_CATALOG_SOURCE=json
COMPASS_LLM_MODE=auto
# Optional: enables the LLM stages.
OPENAI_API_KEY=
```

Create `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Build the retrieval assets once. The first run downloads the embedding model; rebuild after changing the catalog or training labels.

```bash
make assets
```

Then use two terminals:

```bash
make api        # http://localhost:8000
```

```bash
make frontend   # http://localhost:3000
```

Open **`http://localhost:3000`**. Navigate to `/explore`, `/ask`, or `/plan` (My Space). API documentation is at `http://localhost:8000/docs`; `/api/health` reports the catalog source and lifecycle counts.

<details>
<summary><strong>Connect Supabase and student accounts</strong></summary>

For a shared catalog, set `COMPASS_CATALOG_SOURCE=postgres` and `SUPABASE_DB_URL` in the root `.env`. For signed-in plans, add `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` to `frontend/.env.local`.

The database URL is secret; frontend Supabase values are public configuration protected by row-level security. Follow the [Data and Setup Guide](docs/DATA_GUIDE.md#2-one-time-setup) for schema, catalog loading, and access setup.

</details>

<details>
<summary><strong>Choose the chatbot execution mode</strong></summary>

| Mode | Behavior |
|---|---|
| `auto` | Uses LLM stages when configured; failed or unavailable stages fall back visibly to heuristics |
| `required` | Requires a key and successful LLM stages; failures return an error |
| `off` | Explicit heuristic planning, synthesis, and verification with the same FAISS retrieval and reranking |

All modes need prepared search assets. Missing or mismatched artifacts produce a setup error rather than silently switching to keyword-only search.

</details>

## Deploy

**Live:** website at <https://emorycompass.com>, API at <https://lucylqccc-emory-compass-api.hf.space> ([health check](https://lucylqccc-emory-compass-api.hf.space/api/health), [interactive API docs](https://lucylqccc-emory-compass-api.hf.space/docs)).

The website deploys to Vercel and the API to a free Hugging Face Docker Space. The [`Dockerfile`](Dockerfile) builds a self-contained API image with the catalog, embedding model and search index inside. Follow the [Deployment guide](docs/DEPLOYMENT.md) for the one-time setup, the optional `emorycompass.com` domain, and demo-day tips.

## Develop and verify

```bash
make check      # backend tests, frontend tests, typecheck, and production build
```

For catalog updates, maintenance, and database publishing, start with the [Data and Setup Guide](docs/DATA_GUIDE.md). The original technical overview is preserved in [Implementation and Maintenance Notes](docs/IMPLEMENTATION_NOTES.md).

| Guide | Use it for |
|---|---|
| [User Guide](docs/USER_GUIDE.md) | How students use Explore, Ask Compass and My Space |
| [Deployment Guide](docs/DEPLOYMENT.md) | Hosting the website and API, domains, and release routine |
| [Sustainability](docs/SUSTAINABILITY.md) | Environmental, technical, social and economic sustainability choices and handoff |
| [Data and Setup Guide](docs/DATA_GUIDE.md) | Local setup, catalog curation, Supabase, publishing, and troubleshooting |
| [Agent Architecture](docs/AGENT_ARCHITECTURE.md) | Retrieval, evidence alignment, session reuse, and verification modes |
| [Implementation Notes](docs/IMPLEMENTATION_NOTES.md) | Configuration, lifecycle rules, data policy, and maintenance commands |
| [Showcase Demo](docs/SHOWCASE_DEMO.md) | Script for the final presentation |
| [Project Proposal](docs/PROJECT_PROPOSAL.md) | Product goals and original scope |
| [Source Registry](docs/SOURCE_REGISTRY.csv) | Official source entry points and review cadence |

---

**An independent student-built project for academic and career exploration**, built for CS 370 (Computer Science Practicum), Fall 2026, by Nicole Chen, Alice Li, Peter Chen, David Li and Lucy Li.

Emory Compass is not an official Emory University service. Open the original source to confirm opportunities, eligibility, deadlines, and availability.
