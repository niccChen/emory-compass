# Emory Academic & Career Compass

Emory Compass is a source-grounded discovery and planning application for Emory students. It brings selected faculty research profiles, academic events, career events, and internship resources into one searchable catalog, then lets students save useful results and manage their next steps.

This repository is an independent project. Its evidence-first agent architecture is adapted from the MIT-licensed PatentAgent project; the Compass domain model, database, search rules, product interface, and planning workflow are new. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Current MVP

- Source-backed faculty, event, and career-resource catalog
- Deterministic intent planner with multi-turn working-set reuse
- Explainable lexical and profile-aware ranking
- Evidence-first answers with source and freshness verification
- Explore, Ask Compass, and My Plan interfaces
- Browser-local My Plan fallback for demos
- Supabase schema for authenticated profiles, saved items, external internships, and tasks
- FastAPI backend and Next.js frontend

The seed catalog is deliberately small. It proves the workflow without claiming complete coverage of Emory opportunities.

## Architecture

```text
Official Emory sources
        |
        v
Curated catalog / Supabase
        |
        v
Intent + constraints -> retrieve -> rank -> evidence -> answer -> verify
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

## Documentation

- [Project proposal](docs/PROJECT_PROPOSAL.md)
- [PatentAgent adaptation map](docs/ADAPTATION_MAP.md)
- [MVP delivery plan](docs/DELIVERY_PLAN.md)
- [Supabase schema](supabase/schema.sql)

