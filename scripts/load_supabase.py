# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Load the catalog, sources and faculty data into Supabase Postgres.

Usage:
    supabase start                                          # local stack
    PYTHONPATH=backend .venv/bin/python scripts/build_sources.py
    PYTHONPATH=backend .venv/bin/python scripts/load_supabase.py [--db-url URL]

Reads backend/data/sources.json, <dept>_faculty.json, curation vocabularies and seed_catalog.json,
and writes them in one transaction with a direct database connection (bypassing RLS, like the
service role). Re-running is safe: rows are upserted; faculty keywords, notes and areas are
replaced; catalog records that disappear are unpublished rather than deleted, so students'
saved items are never removed by a data refresh.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import psycopg

from build_faculty import DEPARTMENTS
from build_sources import normalize_url


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "backend/data"
LOCAL_DB_URL = "postgresql://postgres:postgres@127.0.0.1:54322/postgres"
CHECK_METHODS = {"verified": "quote_script", "manual": "quote_browser"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-url", default=os.environ.get("SUPABASE_DB_URL", LOCAL_DB_URL))
    args = parser.parse_args()

    sources = load_json(DATA / "sources.json")
    source_by_url = {normalize_url(s["url"]): s["id"] for s in sources}
    catalog = load_json(DATA / "seed_catalog.json")

    def source_id(url: str) -> str:
        try:
            return source_by_url[normalize_url(url)]
        except KeyError:
            raise SystemExit(f"{url} is not in sources.json; rerun scripts/build_sources.py") from None

    with psycopg.connect(args.db_url) as conn, conn.cursor() as cur:
        for s in sources:
            cur.execute(
                """insert into public.sources (id, layer, kind, name, unit, url, status, check_method, last_checked,
                       recheck_interval_days, check_scope, notes, also_relevant_to, affiliation_basis, affiliation_evidence_url)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   on conflict (id) do update set layer=excluded.layer, kind=excluded.kind, name=excluded.name,
                       unit=excluded.unit, url=excluded.url, status=excluded.status, check_method=excluded.check_method,
                       last_checked=excluded.last_checked, recheck_interval_days=excluded.recheck_interval_days,
                       check_scope=excluded.check_scope, notes=excluded.notes, also_relevant_to=excluded.also_relevant_to,
                       affiliation_basis=excluded.affiliation_basis, affiliation_evidence_url=excluded.affiliation_evidence_url""",
                (s["id"], s["layer"], s["kind"], s.get("name"), s.get("unit"), s["url"], s["status"], s["check_method"],
                 s["last_checked"], s.get("recheck_interval_days"), s.get("check_scope"), s.get("notes"),
                 s.get("also_relevant_to", []), s.get("affiliation_basis"), s.get("affiliation_evidence_url")))
        cur.execute("delete from public.source_entry_points")
        cur.executemany("insert into public.source_entry_points values (%s, %s)",
                        [(s["id"], e) for s in sources if s["layer"] == "evidence_page" for e in s["entry_source_ids"]])

        faculty_count = keyword_count = 0
        for key, dept in DEPARTMENTS.items():
            cur.execute(
                """insert into public.departments (id, name, directory_url, entry_source_id) values (%s,%s,%s,%s)
                   on conflict (id) do update set name=excluded.name, directory_url=excluded.directory_url,
                       entry_source_id=excluded.entry_source_id""",
                (key, dept["name"], dept["directory_url"], dept["registry_id"]))
            vocabulary = load_json(DATA / f"curation/{key}_faculty_curation.json")["research_area_vocabulary"]
            for name in vocabulary:
                cur.execute("insert into public.research_areas (department_id, name) values (%s,%s) "
                            "on conflict (department_id, name) do nothing", (key, name))
            cur.execute("select name, id from public.research_areas where department_id = %s", (key,))
            area_ids = dict(cur.fetchall())

            for f in load_json(DATA / f"{key}_faculty.json"):
                statement = f["research_statement"]
                profile = next(r["profile_url"] for r in catalog if r["id"] == f["id"])
                cur.execute(
                    """insert into public.faculty (id, department_id, name, title, rank, appointment_type, admin_roles, office,
                           email, directory_url, profile_url, lab_name, lab_url, personal_url, scholar_url, entry_source_id,
                           research_statement, research_statement_source_id, courses, last_verified_at, published)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true)
                       on conflict (id) do update set department_id=excluded.department_id, name=excluded.name,
                           title=excluded.title, rank=excluded.rank, appointment_type=excluded.appointment_type,
                           admin_roles=excluded.admin_roles, office=excluded.office, email=excluded.email,
                           directory_url=excluded.directory_url, profile_url=excluded.profile_url, lab_name=excluded.lab_name,
                           lab_url=excluded.lab_url, personal_url=excluded.personal_url, scholar_url=excluded.scholar_url,
                           entry_source_id=excluded.entry_source_id, research_statement=excluded.research_statement,
                           research_statement_source_id=excluded.research_statement_source_id, courses=excluded.courses,
                           last_verified_at=excluded.last_verified_at, published=true""",
                    (f["id"], key, f["name"], f["title"], f["rank"], f["appointment_type"], f["admin_roles"], f["office"],
                     f["email"], f["directory_url"], profile, f["lab_name"], f["lab_url"], f["personal_url"],
                     f["scholar_url"], f["entry_source_id"], statement["text"] if statement else None,
                     source_id(statement["source_url"]) if statement else None, f["courses"], f["last_verified_at"]))
                for table in ("faculty_keywords", "faculty_notes", "faculty_research_areas"):
                    cur.execute(f"delete from public.{table} where faculty_id = %s", (f["id"],))
                cur.executemany(
                    "insert into public.faculty_research_areas values (%s, %s)",
                    [(f["id"], area_ids[a]) for a in f["research_areas"]])
                cur.executemany(
                    """insert into public.faculty_keywords (faculty_id, position, keyword, evidence_text, source_id, check_method)
                       values (%s,%s,%s,%s,%s,%s)""",
                    [(f["id"], i, k["keyword"], k["text"], source_id(k["source_url"]), CHECK_METHODS[k["check"]])
                     for i, k in enumerate(f["keywords"])])
                notes = [("student", n) for n in f["student_notes"]] + [("status", n) for n in f["status_notes"]] \
                    + [("appointment", n) for n in f["secondary_appointments"]]
                cur.executemany(
                    """insert into public.faculty_notes (faculty_id, kind, text, source_id, check_method)
                       values (%s,%s,%s,%s,%s)""",
                    [(f["id"], kind, n["text"], source_id(n["source_url"]), CHECK_METHODS[n["check"]]) for kind, n in notes])
                faculty_count += 1
                keyword_count += len(f["keywords"])

        columns = ["id", "record_type", "title", "organization", "department", "summary", "tags", "audience",
                   "event_start", "event_end", "location", "source_name", "source_url", "source_excerpt",
                   "source_passages", "contact_url", "registration_url", "lab_url", "personal_url", "profile_url",
                   "last_verified_at", "added_on"]
        array_columns = {"tags", "audience", "source_passages"}
        for r in catalog:
            # Older hand-written records omit empty list fields; the columns are NOT NULL arrays.
            values = [r.get(c, [] if c in array_columns else None) for c in columns]
            faculty_id = r["id"] if r["record_type"] == "faculty" else None
            cur.execute(
                f"""insert into public.catalog_records ({", ".join(columns)}, faculty_id, published)
                    values ({", ".join(["%s"] * len(columns))}, %s, true)
                    on conflict (id) do update set {", ".join(f"{c}=excluded.{c}" for c in columns[1:])},
                        faculty_id=excluded.faculty_id, published=true""",
                (*values, faculty_id))
        cur.execute("update public.catalog_records set published = false where not (id = any(%s))",
                    ([r["id"] for r in catalog],))
        unpublished = cur.rowcount
        conn.commit()

    print(f"Loaded {len(sources)} sources, {len(DEPARTMENTS)} departments, {faculty_count} faculty "
          f"({keyword_count} keywords), {len(catalog)} catalog records; unpublished {unpublished} stale records.")


if __name__ == "__main__":
    main()
