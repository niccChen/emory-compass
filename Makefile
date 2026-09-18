.PHONY: api frontend test check

api:
	PYTHONPATH=backend .venv/bin/uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	PYTHONPATH=backend .venv/bin/pytest -q tests

check: test
	cd frontend && npm run typecheck
	cd frontend && npm run build

