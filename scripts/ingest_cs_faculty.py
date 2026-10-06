"""Convert backend/data/cs_faculty.json into faculty records in the seed catalog.

Usage:
    PYTHONPATH=backend .venv/bin/python scripts/build_cs_faculty.py   # refresh cs_faculty.json first
    PYTHONPATH=backend .venv/bin/python scripts/ingest_cs_faculty.py [--dry-run]

Each record cites one page: the page its research statement came from (or, without a
statement, the page most of its keywords came from). Only text from that page goes into
source_excerpt and source_passages, so search citations point at the page that says it.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from app.models import OpportunityRecord


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "backend/data/seed_catalog.json"
FACULTY_PATH = ROOT / "backend/data/cs_faculty.json"
DEPARTMENT = "Computer Science"
NOT_RECRUITING_NOTE = "Research profile; availability of student positions is not confirmed."
SOURCE_NAMES = {
    "https://computerscience.emory.edu/people/index.html": "Emory Computer Science Faculty Directory",
    "https://college.emory.edu/stories/new-faculty-2025/": "Emory College New Faculty 2025",
}


def source_name(faculty: dict, url: str) -> str:
    if url in SOURCE_NAMES:
        return SOURCE_NAMES[url]
    if faculty["lab_url"] and url.startswith(faculty["lab_url"]) and faculty["lab_name"]:
        return faculty["lab_name"]
    return f"{faculty['name']} research website"


def to_record(faculty: dict) -> dict:
    evidence = [faculty["research_statement"], *faculty["keywords"], *faculty["status_notes"]]
    evidence = [item for item in evidence if item]
    statement = faculty["research_statement"]
    cited_url = statement["source_url"] if statement else Counter(k["source_url"] for k in faculty["keywords"]).most_common(1)[0][0]
    passages = list(dict.fromkeys(item["text"] for item in evidence if item["source_url"] == cited_url))
    if cited_url == faculty["directory_url"]:
        passages += [p for p in faculty["directory_passages"] if p not in passages]
    keywords = [k["keyword"] for k in faculty["keywords"]]
    summary = " ".join(filter(None, [
        f"{faculty['title']}." if faculty["title"] else "",
        f"Research interests: {', '.join(keywords)}." if keywords else "",
        *(f"Note from {source_name(faculty, n['source_url'])}: {n['text']}." for n in faculty["status_notes"]),
        NOT_RECRUITING_NOTE,
    ]))
    record = {
        "id": faculty["id"],
        "record_type": "faculty",
        "title": faculty["name"],
        "organization": "Emory University",
        "department": faculty["department"],
        "summary": summary,
        "tags": keywords,
        "audience": [],
        "event_start": None,
        "event_end": None,
        "location": faculty["office"],
        "source_name": source_name(faculty, cited_url),
        "source_url": cited_url,
        "source_excerpt": statement["text"] if statement else "; ".join(passages[:3]),
        "contact_url": faculty["directory_url"],
        "registration_url": None,
        "lab_url": faculty["lab_url"],
        "personal_url": faculty["personal_url"],
        "last_verified_at": faculty["last_verified_at"],
        "source_passages": passages,
    }
    OpportunityRecord.model_validate(record)
    return record


def merge(catalog: list[dict], new_records: list[dict]) -> list[dict]:
    """Replace this department's faculty records and keep every other record."""
    others = [r for r in catalog if not (r["record_type"] == "faculty" and r.get("department") == DEPARTMENT)]
    return sorted(new_records, key=lambda r: r["id"]) + others


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print records instead of writing the catalog.")
    args = parser.parse_args()
    records = [to_record(f) for f in json.loads(FACULTY_PATH.read_text(encoding="utf-8"))]
    if args.dry_run:
        print(json.dumps(records, indent=2, ensure_ascii=False))
        return
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    merged = merge(catalog, records)
    CATALOG_PATH.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} CS faculty records; catalog now has {len(merged)} records.")


if __name__ == "__main__":
    main()
