# Implementation and Maintenance Notes

Emory Compass is a source-grounded discovery and planning application for Emory students. It brings selected faculty research profiles, academic events, career events, and internship resources into one searchable catalog, then lets students save useful results and manage their next steps.

## Current Features

- Source-backed faculty, event, and career-resource catalog
- Heuristic and structured LLM turn planning with multi-turn working-set reuse
- Shared persistent FAISS IndexFlatIP index over normalized sentence embeddings
- Coarse recall of max(4k, 12) filter-eligible candidates, followed by a trained three-feature linear reranker
- Requirement-to-passage alignment using segment BM25 and heuristic or LLM evidence checks
- Evidence-bounded answer generation and a separate answer verification stage
- Explore, Ask Compass, and My Plan interfaces
- Read-time catalog lifecycle: past events are hidden; faculty and career resources remain visible with a re-verification notice after 45 days
- Browser-local My Plan fallback for demos
- Supabase Postgres schema and loader for sources, faculty research profiles, the catalog, and students' saved items, external internships and tasks
- FastAPI backend and Next.js frontend

The seed catalog is deliberately small. It proves the workflow without claiming complete coverage of Emory opportunities. The included relevance labels are developer-authored examples for bootstrapping training, not an evaluation set. The learned model needs larger reviewed Emory training data and held-out evaluation before quality claims can be made.

## Architecture

```text
Official Emory sources
        |
        v
Curated catalog -> shared persistent FAISS index
        |
        v
Plan + requirements -> coarse recall -> learned rerank
        -> passage alignment -> grounded answer -> verification
        |
        v
Explore / Ask Compass / My Plan
```

## Quick Start

Requirements: Python 3.10+, Node.js 20.9+ and npm. Full instructions, including how to update the dataset, are in the **[Data and Setup Guide](DATA_GUIDE.md)**.

```bash
cp .env.example .env
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
```

Connect to the shared Supabase project ([guide §2](DATA_GUIDE.md#2-one-time-setup)):

- `.env`: `SUPABASE_DB_URL` (Session pooler connection string; ask an admin for the password, never commit it). Without it, set `COMPASS_CATALOG_SOURCE=json` to run offline from `backend/data/seed_catalog.json`.
- `frontend/.env.local`: `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`, `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (public values from the dashboard's **Connect** dialog). Without them My Plan runs in browser-only demo mode.

Build the search index once (downloads the embedding model on first run), then start the API and the frontend in two terminals:

```bash
make assets
make api        # http://localhost:8000 (API docs at /docs)
make frontend   # http://localhost:3000
```

The default encoder is `sentence-transformers/all-mpnet-base-v2` (768 dimensions). The shared files are `index.faiss`, `metadata.parquet`, and `manifest.json`; the reranker is a `StandardScaler` + `LogisticRegression` pipeline (`liblinear`, `C=4.0`). Rebuild assets (`make assets`) and restart the API when the catalog, embedding model or labels change. Assets are generated locally and excluded from Git. No keyword-only search is substituted if an index or model is missing.

Set `OPENAI_API_KEY` in `.env` to enable structured LLM planning, requirement decomposition, evidence review, generation and semantic answer review. `COMPASS_LLM_MODE=auto` uses visible heuristic fallbacks when the key is missing or a call fails. `required` fails explicitly instead of substituting a heuristic; `off` explicitly selects heuristics. All three modes retain FAISS recall and learned reranking. An AI review is not a correctness guarantee.

### Updating data

```bash
make faculty DEPT=cs   # rebuild one department (cs, nbb, biology, chemistry, dds) after editing its curation file
make publish           # regenerate sources, run tests, load Supabase, rebuild the search index
```

Then restart the API. See [guide §4–§6](DATA_GUIDE.md#4-update-the-dataset) for editing faculty, events and resources, and for adding a department.

## Verification

```bash
make check   # backend tests, frontend typecheck and build
```

## Data Policy

- The product stores public Emory records with an official source URL, source excerpt, and verification date.
- It does not infer whether a professor is recruiting.
- It does not scrape authenticated Handshake listings.
- Students can save external Handshake or internship links to their own plan.
- A missing or stale source is surfaced instead of being presented as verified fact.

Catalog lifecycle uses `America/New_York`. Events are active until their timezone-aware `event_end`, then expired. Faculty and `career_resource` records (including long-term programs) are active through 45 calendar days after `last_verified_at`, then stale. The API computes status on each request. A link check never advances the date. The standard process calls for human source review. The December 13 faculty refresh used the [AI-assisted review described below](#ai-assisted-source-review-and-human-validation).

`GET /api/catalog` returns `lifecycle_status` and hides expired events by default; `?include_expired=true` includes them for inspection. `GET /api/health` reports total, visible, stale and expired counts. Search and follow-ups also filter expired records, and search result cards receive the same lifecycle field. Explore keeps stale records visible with “Needs re-verification” and the original verification date. My Plan's personal progress statuses are separate from catalog lifecycle.

### AI-Assisted Source Review and Human Validation

The December 13, 2026 refresh retained all catalog IDs and the 45-day rule. The [source registry](SOURCE_REGISTRY.csv) records the method for each of the five faculty directories and two career guides.

| Records | Previous recorded check | December 13 source review | Human validation |
|---|---|---|---|
| 134 faculty profiles | October 6, 2026 | AI-assisted comparison of directory entries, titles, research evidence and links | Pending |
| [Handshake events](https://cpd.emory.edu/resources/how-to-find-and-rsvp-for-employer-information-sessions-and-events/) and [resume guidance](https://cpd.emory.edu/resources/what-to-include-in-your-resume/) | October 5, 2026 | Both excerpts matched the public CPD guides | Confirmed |

For this faculty refresh, `last_verified_at` records the source comparison date. The comparison matched 965 of 972 original passages after normalizing punctuation and spacing. It included browser-rendered pages. After editing the affected records, all 971 retained or added passages matched their cited pages. These checks do not establish whether a lab accepts students.

- Updated evidence for [Paul Townend](https://paultownend.com/) and [Temiloluwa Prioleau](https://ah-lab.t-prioleau.com/). Removed an unsupported tag for [Eugene Agichtein](http://www.cs.emory.edu/~eugene/) and an outdated fall availability note for [Anita Devineni](https://devinenilab.org/join-us).
- Updated two titles in the [Chemistry directory](https://chemistry.emory.edu/people/index.html) and kept [David Hirshberg's department profile](https://datascience.emory.edu/people/bios/hirshberg-david.html) after his personal site returned HTTP 410.
- Restored working links for [Ilya Nemenman](https://nemenmanlab.org/), [Maggie Penn](https://www.elizabethmpenn.com/) and [Ruoxuan Xiong](https://www.ruoxuanxiong.com/). Added the sabbatical note from the Nemenman Lab.

Separately, five event excerpts were aligned with their source pages. The [Met listing](https://cpd.emory.edu/events/2027/01/06/intern-at-the-met-the-metropolitan-museum-of-art-3/) spans January 6–31, 2027. The session lasts 45 minutes. Event visibility follows the listing's end time.

## Data and Database

Catalog data is collected offline; the agent only searches the stored catalog and never fetches websites at query time. The repo is the source of truth and Supabase holds a published copy:

- `docs/SOURCE_REGISTRY.csv`: hand-maintained entry points, re-check intervals and caveats.
- `backend/data/curation/<dept>_faculty_curation.json`: hand-curated links, research areas, keywords and notes. Every keyword carries a verbatim quote and source URL, and `scripts/build_faculty.py` re-checks each quote against the live page.
- `backend/data/seed_catalog.json`: every searchable record (faculty generated per department; events and resources written by hand).
- `backend/data/sources.json`: generated by `scripts/build_sources.py`; every page the data cites, traced to its registry entry point, including rejected dead or private links.

Faculty coverage: all 31 core CS faculty, the 9 active primary-appointment NBB faculty, 38 of 40 listed Biology faculty, the 32 primary-appointment Chemistry faculty, and 24 of 26 core DDS faculty (exclusions and reasons are in the curation files). Lab links are standalone lab sites only; otherwise the personal homepage is used. Every faculty record also has a `profile_url`: the official bio page, or for CS and Chemistry the directory with a `#:~:text=` fragment that scrolls to the name. Faculty-written notes about students or leave are stored separately and never presented as recruiting status.

The schema is in `supabase/migrations/`. Sources, departments, faculty, keywords, notes and the catalog are publicly readable; profiles, saved items, external opportunities and tasks are private to each signed-in user (row-level security). `scripts/load_supabase.py` loads everything in one transaction, is safe to re-run, and unpublishes (rather than deletes) records that disappear, so students' saved items survive refreshes.

The API reads published records from Supabase by default (`COMPASS_CATALOG_SOURCE=postgres`); `/api/health` reports the active source, and an unreachable database returns a 503 that says how to fix it. Tests always use the JSON file; `COMPASS_TEST_POSTGRES=1 pytest tests/test_catalog_source.py` checks that Postgres and JSON hold identical records.

Students sign in at `/login` with an `@emory.edu` email and a password. A database trigger rejects other domains for any client. Email confirmation is off, so no email is sent and the app checks the domain, not ownership of the inbox; turn confirmation back on with custom SMTP before a real launch.

## Documentation

- [Project proposal](PROJECT_PROPOSAL.md)
- [Agent architecture and operating guide](AGENT_ARCHITECTURE.md)
- [Data and setup guide](DATA_GUIDE.md)
- [Delivery plan](DELIVERY_PLAN.md)
- [Supabase migrations](../supabase/migrations/)
