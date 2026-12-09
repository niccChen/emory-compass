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

[Explore the product](#one-compass-three-ways-forward) · [Meet the chatbot](#ask-compass-a-chatbot-for-finding-your-next-step) · [User guide](docs/USER_GUIDE.md) · [Run locally](#run-locally) · [Deploy](docs/DEPLOYMENT.md) · [How it works](#from-question-to-evidence) · [Developer guide](docs/DATA_GUIDE.md)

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

## From question to evidence

```mermaid
flowchart LR
    A[Student question] --> B[Plan and identify requirements]
    B --> C[Search the curated catalog]
    C --> D[Recall and rerank]
    D --> E[Align source passages]
    E --> F[Generate a grounded answer]
    F --> G[Check evidence and citations]
    G --> H[Read sources / ask a follow-up / save a result]
```

| Layer | What it does |
|---|---|
| **Next.js + React + TypeScript** | Explore, Ask Compass, My Space, and account interfaces |
| **FastAPI + Python** | Catalog, search, session state, and lifecycle-aware responses |
| **FAISS + sentence embeddings** | Shared persistent semantic-retrieval index |
| **Learned reranker** | Combines dense, BM25, and field-lexical relevance features |
| **Evidence alignment and review** | Relates requirements to passages; checks answers and citation URLs |
| **Supabase Postgres + Edge Functions** | Published catalog data, per-student plans and settings, scheduled email reminders |

Retrieval currently uses illustrative training labels. See the [agent architecture guide](docs/AGENT_ARCHITECTURE.md) for evaluation limitations and detailed stage behavior.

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
