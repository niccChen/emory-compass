.PHONY: api frontend test check check-openai faculty sources assets migrate load publish

PY := .venv/bin/python
# Load .env (SUPABASE_DB_URL etc.) into each recipe that talks to Supabase.
ENV := set -a; [ -f .env ] && . ./.env; set +a;

api:
	PYTHONPATH=backend .venv/bin/uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	PYTHONPATH=backend .venv/bin/pytest -q tests

check: test
	cd frontend && npm test
	cd frontend && npm run typecheck
	cd frontend && npm run build

# Makes one small billable request; does not print the API key or change the catalog.
check-openai:
	PYTHONPATH=backend $(PY) scripts/check_openai.py

# Rebuild one department from its live directory + curation file, then update seed_catalog.json.
# Usage: make faculty DEPT=cs   (cs, nbb, biology, chemistry, dds)
faculty:
	@test -n "$(DEPT)" || (echo "Usage: make faculty DEPT=<cs|nbb|biology|chemistry|dds>"; exit 1)
	PYTHONPATH=backend $(PY) scripts/build_faculty.py --department $(DEPT)
	PYTHONPATH=backend $(PY) scripts/ingest_faculty.py --department $(DEPT)
	PYTHONPATH=backend $(PY) scripts/build_sources.py

# Regenerate backend/data/sources.json from the registry CSV and all faculty data.
sources:
	PYTHONPATH=backend $(PY) scripts/build_sources.py

# Rebuild the search index and reranker from the configured catalog source.
assets:
	$(ENV) PYTHONPATH=backend $(PY) -m app.agent.prepare_assets

# Apply new SQL files in supabase/migrations to the Supabase project.
migrate:
	$(ENV) supabase db push --db-url "$$SUPABASE_DB_URL"

# Copy sources, faculty and catalog data from the repo into Supabase (safe to re-run).
load:
	$(ENV) PYTHONPATH=backend:scripts $(PY) scripts/load_supabase.py

# After editing data: check it, push it to Supabase, and rebuild the search index.
publish: sources test load assets
	@echo "Published. Restart the API (make api) so it picks up the new catalog and index."
