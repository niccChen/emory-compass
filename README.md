# Emory Academic & Career Compass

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
- Supabase schema for authenticated profiles, saved items, external internships, and tasks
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

## Local Development

Requirements: Node.js 20.9+, Python 3.10+, and npm.

```bash
cp .env.example .env
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
```

Build the index and train the reranker once before starting the API (the first run downloads the configured embedding model):

```bash
PYTHONPATH=backend .venv/bin/python -m app.agent.prepare_assets
```

The default encoder is `sentence-transformers/all-mpnet-base-v2` (768 dimensions). The shared files are `index.faiss`, `metadata.parquet`, and `manifest.json`; the reranker is a `StandardScaler` + `LogisticRegression` pipeline (`liblinear`, `C=4.0`). Rebuild assets and restart the API when the catalog, embedding model or labels change. Assets are generated locally and excluded from Git. No keyword-only search is substituted if an index or model is missing.

Set `OPENAI_API_KEY` in `.env` to enable structured LLM planning, requirement decomposition, evidence review, generation and semantic answer review. `COMPASS_LLM_MODE=auto` uses visible heuristic fallbacks when the key is missing or a call fails. `required` fails explicitly instead of substituting a heuristic; `off` explicitly selects heuristics. All three modes retain FAISS recall and learned reranking. An AI review is not a correctness guarantee.

Run the API:

```bash
PYTHONPATH=backend .venv/bin/uvicorn app.main:app --reload --port 8000
```

Run the frontend in a second terminal:

```bash
cd frontend
npm run dev
```

Open `http://localhost:3000`. API documentation is available at `http://localhost:8000/docs`.

## Verification

```bash
PYTHONPATH=backend .venv/bin/pytest -q tests
cd frontend && npm run typecheck && npm run build
```

## Data Policy

- The product stores public Emory records with an official source URL, source excerpt, and verification date.
- It does not infer whether a professor is recruiting.
- It does not scrape authenticated Handshake listings.
- Students can save external Handshake or internship links to their own plan.
- A missing or stale source is surfaced instead of being presented as verified fact.

Catalog lifecycle uses `America/New_York`. Events are active until their timezone-aware `event_end`, then expired. Faculty and `career_resource` records (including long-term programs) are active through 45 calendar days after `last_verified_at`, then stale. Only a human source review should update that date. Status is computed on each request, never stored in seed data or the search index.

`GET /api/catalog` returns `lifecycle_status` and hides expired events by default; `?include_expired=true` includes them for inspection. `GET /api/health` reports total, visible, stale and expired counts. Search and follow-ups also filter expired records, and search result cards receive the same lifecycle field. Explore keeps stale records visible with “Needs re-verification” and the original verification date. My Plan's personal progress statuses are separate from catalog lifecycle.

## Catalog Data

Catalog data is collected offline; the agent only searches the stored catalog and never fetches websites at query time. [SOURCE_REGISTRY.csv](docs/SOURCE_REGISTRY.csv) is the maintainers' list of official entry points, re-check intervals and caveats.

Faculty are built per department (`cs`: all 31 core CS faculty; `nbb`: the 9 active faculty with primary NBB appointments; `biology`: 38 of the 40 listed Biology faculty, with exclusions and reasons recorded in the curation file; `chemistry`: the 32 primary-appointment Chemistry faculty; `dds`: 24 of the 26 core Data & Decision Sciences faculty) in two steps:

```bash
PYTHONPATH=backend .venv/bin/python scripts/build_faculty.py --department nbb   # directory + curation -> backend/data/nbb_faculty.json
PYTHONPATH=backend .venv/bin/python scripts/ingest_faculty.py --department nbb  # nbb_faculty.json -> seed_catalog.json
```

Hand-curated links, research areas and keywords live in `backend/data/curation/<dept>_faculty_curation.json`; each department has its own research-area vocabulary. Each keyword carries a verbatim quote and source URL; the build re-checks every quote against the live page and fails if one is missing. Lab links are standalone lab sites only; otherwise the personal homepage is used. Every faculty record also has a `profile_url`: the official bio page, or for CS and Chemistry (one-page directories with no per-person anchors) the directory with a `#:~:text=` fragment that scrolls to the name in supporting browsers. Faculty-written notes about students or leave are stored separately and are not presented as recruiting status. Rebuild assets after ingesting.

## Documentation

- [Project proposal](docs/PROJECT_PROPOSAL.md)
- [Agent architecture and operating guide](docs/AGENT_ARCHITECTURE.md)
- [Delivery plan](docs/DELIVERY_PLAN.md)
- [Supabase schema](supabase/schema.sql)
