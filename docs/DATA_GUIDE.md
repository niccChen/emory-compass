# Data and Setup Guide

How to run Emory Compass against the shared Supabase project, update the dataset, and publish changes so the frontend shows them. Read the [README](../README.md) first for what the app does.

- [1. How the pieces fit](#1-how-the-pieces-fit)
- [2. One-time setup](#2-one-time-setup)
- [3. Run the app](#3-run-the-app)
- [4. Update the dataset](#4-update-the-dataset)
- [5. Publish changes](#5-publish-changes)
- [6. Add a new department](#6-add-a-new-department)
- [7. Change the database schema](#7-change-the-database-schema)
- [8. Troubleshooting](#8-troubleshooting)
- [9. Rules that keep the data trustworthy](#9-rules-that-keep-the-data-trustworthy)

## 1. How the pieces fit

```text
Official Emory pages                                   (directories, bios, lab sites)
      │  scripts/build_faculty.py  ── checks every quote against the live page
      ▼
backend/data/curation/<dept>_faculty_curation.json     (hand-edited: links, keywords, notes)
backend/data/<dept>_faculty.json                       (generated per department)
      │  scripts/ingest_faculty.py
      ▼
backend/data/seed_catalog.json                         (all searchable records; committed to Git)
backend/data/sources.json  ◄── scripts/build_sources.py ◄── docs/SOURCE_REGISTRY.csv
      │  scripts/load_supabase.py
      ▼
Supabase Postgres  ──►  FastAPI (reads published records)  ──►  Next.js frontend
                         + local search index (make assets)       + student sign-in / My Plan
```

- **The repo is the source of truth.** Supabase holds a published copy. Edit files, commit them, then load them into Supabase. Never edit catalog rows in the Supabase dashboard: the next load overwrites them.
- **The agent never browses the web at query time.** It only searches the stored catalog and its local index.
- **Students' data** (accounts, saved items, notes) lives only in Supabase and is private to each student. Loading catalog data never deletes it.

| File | Edited by | Purpose |
| --- | --- | --- |
| `docs/SOURCE_REGISTRY.csv` | Hand | Entry points to check (directories, calendars, program pages), re-check interval, caveats. Keep it short; do not add individual bio or lab pages. |
| `backend/data/curation/<dept>_faculty_curation.json` | Hand | Per-person links, research areas, keywords with evidence quotes, notes, exclusions, dead links. |
| `backend/data/<dept>_faculty.json` | `make faculty` | Directory facts plus curation, with every quote's check result. |
| `backend/data/seed_catalog.json` | `make faculty` (faculty) / hand (events, resources) | Every record the app can search. |
| `backend/data/sources.json` | `make sources` | Registry entry points plus every page the data cites, each traced to its entry point. |
| `supabase/migrations/*.sql` | Hand | Database schema and security rules. |

## 2. One-time setup

Requirements: Python 3.10+, Node.js 20.9+, npm, and the [Supabase CLI](https://supabase.com/docs/guides/cli) (`brew install supabase/tap/supabase`) if you will change the schema.

```bash
git clone https://github.com/niccChen/emory-compass.git
cd emory-compass
cp .env.example .env
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
```

### Get access to the Supabase project

Ask a project admin to invite you: Supabase dashboard → organization → **Team → Invite member** (role **Developer** is enough for data work). Then collect two kinds of values:

| Value | Where to find it | Put it in | Secret? |
| --- | --- | --- | --- |
| `SUPABASE_DB_URL` | Dashboard → **Connect** → **Direct** → Type *URI*, Method **Session pooler** (port 5432). Replace `[YOUR-PASSWORD]` with the database password. | `.env` (repo root) | **Yes.** Get the password from an admin privately. Never commit it or paste it in chat or issues. |
| `NEXT_PUBLIC_SUPABASE_URL` | Dashboard → **Connect** → **Framework** | `frontend/.env.local` | No (public by design) |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Same place (`sb_publishable_…`) | `frontend/.env.local` | No (public by design; row-level security protects private data) |

`.env`:

```bash
SUPABASE_DB_URL=postgresql://postgres.<project-ref>:<password>@aws-0-us-east-1.pooler.supabase.com:5432/postgres
COMPASS_CATALOG_SOURCE=postgres
```

`frontend/.env.local` (Next.js reads this file, not the root `.env`):

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://<project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
```

Both files are in `.gitignore`. If a password leaks, an admin resets it under **Project Settings → Database** and shares the new one.

No database access? Set `COMPASS_CATALOG_SOURCE=json` in `.env` to run entirely from `backend/data/seed_catalog.json`. You can still edit data and open a pull request; an admin publishes it.

### Build the search index

```bash
make assets
```

The first run downloads the embedding model (about 420 MB). Re-run it whenever the catalog changes (section 5).

## 3. Run the app

Two terminals:

```bash
make api        # http://localhost:8000  (docs at /docs, status at /api/health)
```

```bash
make frontend   # http://localhost:3000
```

`/api/health` should show `"catalog_source": "postgres"` and the record count. Pages: `/explore` (browse), `/ask` (questions), `/plan` (My Plan), `/login` (sign in).

**Sign-in:** students create an account at `/login` with an `@emory.edu` email and a password. A database trigger rejects every other domain, even for clients that skip the page. Email confirmation is off, so no email is sent; the app checks the domain, not ownership of the inbox. Without `frontend/.env.local` the app runs in browser-only demo mode.

## 4. Update the dataset

Always work on a branch, and run `make test` before opening a pull request.

### 4a. Re-verify a department (routine refresh)

Faculty records show "Needs re-verification" 45 days after `verified_on`. To refresh a department:

1. Open its curation file, e.g. `backend/data/curation/cs_faculty_curation.json`, and set `"verified_on"` to today (`YYYY-MM-DD`).
2. Run:

   ```bash
   make faculty DEPT=cs
   ```

   This fetches the live directory, checks every quote, rewrites `cs_faculty.json`, updates `seed_catalog.json`, and regenerates `sources.json`.
3. If it stops, fix what it reports (see [Troubleshooting](#8-troubleshooting)), re-run, then [publish](#5-publish-changes).

Department keys: `cs`, `nbb`, `biology`, `chemistry`, `dds`.

### 4b. Edit or add a faculty member

Everyone listed on the department's directory page must have an entry in the curation file (or in `excluded`), or the build stops and names them. An entry looks like:

```json
"Wei Jin": {
  "sources": {"home": "http://www.cs.emory.edu/~wjin30/"},
  "lab_name": null,
  "lab_url": null,
  "personal_url": "http://www.cs.emory.edu/~wjin30/",
  "research_areas": ["Data Mining & Machine Learning", "Bio/Health Informatics"],
  "statement": ["Exact sentence copied from a source page.", "home"],
  "keywords": [
    ["graph machine learning", "Graph Machine Learning", "home"],
    ["graph neural networks", "Graph Neural Networks", "dir"]
  ],
  "student_notes": [["I am actively seeking highly-motivated students for Ph.D.", "home"]],
  "status_notes": [],
  "secondary_appointments": [["with a secondary appointment in the Department of Biostatistics and Bioinformatics", "home"]],
  "dead_links": []
}
```

| Field | Rules |
| --- | --- |
| `sources` | Short names for pages this person's quotes come from. Shared names exist already: `dir` (department directory), `bio` (the person's official bio page, added automatically where one exists), `college22`…`college26` (Emory College new-faculty pages, where defined). |
| `lab_url` | Only a standalone lab website (e.g. `emorynlp.org`). A "lab", "group" or "people" subpage of a personal site is not a lab link; use the personal homepage instead. Labs from previous institutions are excluded. |
| `personal_url` | The person's own homepage, if any. Leave both null if neither exists; the card then links to the official profile. |
| `research_areas` | Must come from the department's `research_area_vocabulary` at the top of the file. |
| `statement` | `[quote, source]` or `null`. |
| `keywords` | `[keyword, quote, source]`. The keyword is your short label; the **quote must appear verbatim** on the source page (case, curly quotes, dashes and spacing are normalized). Aim for 4–10 specific keywords. |
| `student_notes` | The faculty member's own words about students (recruiting, how to reach out, prerequisites). Shown separately; never turned into "is recruiting". |
| `status_notes` | Leave, sabbatical, lab closed, not taking students. Shown in the card summary. Drop notes that are out of date even if a page still shows them. |
| `secondary_appointments` | Other departments, with a quote. |
| `dead_links` | Links you checked and rejected: `{"url", "status", "note"}` with status `not_found`, `unreachable`, `private`, `retired` or `moved`. They are kept so the next person does not search again. |

How to look for links: start at the directory bio; check its "Lab website" / "Personal website" links; if none, search the web for the person's Emory lab or homepage. Open every link before adding it.

Pages that block scripts (for example `scholarblogs.emory.edu`) can still be used: open them in a browser, copy the quote, and add the URL to `rendered_sources` at the top of the curation file. Those quotes are marked as browser-checked instead of failing the build. Use this sparingly.

To leave someone out (visiting faculty, or someone already recorded under another department), add them to `excluded` with a reason. Record a person only once; if they hold two appointments, keep one record and add the other department under `secondary_appointments`.

Then run `make faculty DEPT=<dept>` and [publish](#5-publish-changes).

### 4c. Events and career resources

These are hand-written records in `backend/data/seed_catalog.json` (any record whose `record_type` is not `faculty`). Add or edit them directly:

```json
{
  "id": "career-example-fair-2026-11-12",
  "record_type": "career_event",
  "title": "Example Career Fair",
  "organization": "Emory Career and Professional Development",
  "department": null,
  "summary": "One or two plain sentences.",
  "tags": ["career fair", "networking"],
  "audience": ["all students"],
  "event_start": "2026-11-12T13:00:00-05:00",
  "event_end": "2026-11-12T16:00:00-05:00",
  "location": "Room, building",
  "source_name": "Emory CPD Events",
  "source_url": "https://cpd.emory.edu/events/...",
  "source_excerpt": "A sentence copied from the event page.",
  "contact_url": null,
  "registration_url": null,
  "last_verified_at": "2026-11-01"
}
```

- `record_type` is one of `academic_event`, `career_event`, `career_resource`.
- `id`: lowercase letters, digits and hyphens; include the date for events.
- Events need `event_end` with a timezone offset (`-04:00` in summer, `-05:00` in winter); past events are hidden automatically.
- Copy `source_excerpt` from the page; do not paraphrase.
- Do not copy Handshake job listings; link CPD's public pages instead.

`make test` validates every record. Then [publish](#5-publish-changes).

### 4d. Source registry

`docs/SOURCE_REGISTRY.csv` lists entry points only: one row per directory, calendar, program or resource hub, with the re-check interval and caveats. Add a row when you start collecting from a new kind of page (keep the existing columns; `Last checked` uses `YYYY/M/D`). Individual bio, lab and personal pages are tracked automatically in `sources.json`; do not add them to the CSV.

## 5. Publish changes

After any data change:

```bash
make publish
```

This regenerates `sources.json`, runs the tests, loads everything into Supabase in one transaction, and rebuilds the search index. Then restart the API (`make api`). The frontend reads through the API, so a page refresh shows the new data.

The loader is safe to re-run: rows are upserted, a person's keywords and notes are replaced, and records removed from `seed_catalog.json` are unpublished, not deleted, so students' saved items stay intact.

Commit the changed JSON and CSV files and open a pull request. Data in Supabase that does not match the repo is overwritten by the next `make publish`.

The search index lives on your machine (`backend/data/index`, `backend/data/models`, not in Git). Anyone running the API runs `make assets` after pulling new data.

## 6. Add a new department

1. **Registry:** add the department's faculty directory to `docs/SOURCE_REGISTRY.csv` with a new ID (e.g. `PSYCH-01`).
2. **Parser:** in `scripts/build_faculty.py`, add an entry to `DEPARTMENTS` with `name`, `registry_id`, `directory_url` and a parser. Reuse an existing parser if the page looks the same:
   - `parse_cs_directory`: everyone on one page, bios in pop-up modals.
   - `parse_nbb_directory` / `parse_biology_directory`: directory cards that link to separate bio pages.
   - `parse_dds_directory`: bio pages built from heading and description blocks.
   - `parse_chemistry_directory`: modals with a tagline and a keyword line.

   Otherwise write one that returns a list of dicts with `name`, `role`, `office`, `email`, `scholar_url`, `profile_url`, `directory_areas`, `directory_passages`, `courses` (optionally `admin_roles`). Include only people whose **primary appointment** is in the department.
3. **Curation:** create `backend/data/curation/<key>_faculty_curation.json` with `_about`, `verified_on`, `research_area_vocabulary`, `shared_sources` (at least `dir`), `rendered_sources`, optional `excluded`, and one entry per person ([4b](#4b-edit-or-add-a-faculty-member)). Run `make faculty DEPT=<key>` repeatedly; it names anyone missing.
4. **Wire up:** add the key to `DEPARTMENTS` in `scripts/build_sources.py`; add the directory URL to `SOURCE_NAMES` in `scripts/ingest_faculty.py` if quotes cite it.
5. **Publish** ([section 5](#5-publish-changes)). `load_supabase.py` creates the department and its research areas automatically.

## 7. Change the database schema

Never edit an applied migration. Add a new file with a later timestamp:

```bash
supabase migration new describe_the_change   # creates supabase/migrations/<timestamp>_describe_the_change.sql
```

Write the SQL (new tables need `enable row level security` and explicit policies), then:

```bash
make migrate    # applies new migrations to Supabase
make test
```

If the change affects loaded data, update `scripts/load_supabase.py` and run `make publish`.

## 8. Troubleshooting

| Message | Meaning and fix |
| --- | --- |
| `N evidence checks failed` | A quote is no longer on its page (the page changed) or has a typo. Each failure lists the person, quote and URL. Open the page and update or remove the quote. |
| `unreachable: …` in an evidence check | The page is down or blocks scripts. Retry later, or check it in a browser and use `rendered_sources`. |
| `Directory and curation disagree. Not curated: [...]` | Someone new is on the directory. Add an entry (or exclude them with a reason). `No longer listed` means someone left: remove their entry. |
| `… is not in sources.json; rerun scripts/build_sources.py` | Run `make sources` (or `make faculty`, which includes it). |
| API returns **503** "Catalog source 'postgres' is unavailable" | `SUPABASE_DB_URL` is missing or wrong, the network is down, or the free project is paused (it pauses after a week without use; resume it in the dashboard). Or set `COMPASS_CATALOG_SOURCE=json`. |
| "Agent assets could not be loaded" / "Catalog changed" | The index was built for different data. Run `make assets` and restart the API. |
| Frontend says "demo mode" | `frontend/.env.local` is missing or the dev server started before you created it. Restart `make frontend`. |
| Sign-up says only `@emory.edu` addresses are allowed | Expected for other domains. |

## 9. Rules that keep the data trustworthy

- Every keyword, statement and note carries a verbatim quote and its source URL. Do not invent or paraphrase evidence.
- Use official Emory pages and the faculty member's own lab or homepage. Do not use LinkedIn, RateMyProfessors or other third-party profiles as sources.
- Never state or imply that a professor is recruiting. Their own words go in `student_notes`, quoted.
- Do not scrape authenticated sites (Handshake, Canvas, etc.).
- Never commit `.env`, passwords or service-role keys. The publishable key is public; the database password is not.
- Do not test sign-up, password reset or email-change flows with made-up addresses against the shared project. Bounced emails get the project's email sending restricted. Create test users directly in the database instead, and delete them afterwards.
