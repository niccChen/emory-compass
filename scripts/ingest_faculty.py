# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Convert backend/data/<dept>_faculty.json into faculty records in the seed catalog.

Usage:
    PYTHONPATH=backend .venv/bin/python scripts/build_faculty.py --department nbb   # refresh the JSON first
    PYTHONPATH=backend .venv/bin/python scripts/ingest_faculty.py --department nbb [--dry-run]

Each record cites one page: the page its research statement came from (or, without a
statement, the page most of its keywords came from). Only text from that page goes into
source_excerpt and source_passages, so search citations point at the page that says it.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from app.models import OpportunityRecord


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "backend/data/seed_catalog.json"
NOT_RECRUITING_NOTE = "Research profile; availability of student positions is not confirmed."
SOURCE_NAMES = {
    "https://computerscience.emory.edu/people/index.html": "Emory Computer Science Faculty Directory",
    "https://nbb.emory.edu/people/index.html": "Emory NBB Faculty & Staff",
    "https://biology.emory.edu/people/index.html": "Emory Biology Faculty",
    "https://chemistry.emory.edu/people/index.html": "Emory Chemistry People Directory",
    "https://ethics.emory.edu/our-people/faculty/core/eisen-arri.html": "Emory Center for Ethics",
}
COLLEGE_NEW_FACULTY = re.compile(r"^https://college\.emory\.edu/stories/new-faculty-(\d{4})/$")


def official_profile_url(faculty: dict) -> str:
    """The person's own bio page, else the directory with a text fragment that scrolls to their name.

    CS and Chemistry put everyone on one page with no per-person anchor. Browsers that support
    text fragments (Chrome, Edge, Safari 16.1+, Firefox 131+) jump to and highlight the name;
    others open the directory at the top. '-', '&' and ',' are reserved in fragment syntax.
    """
    if faculty.get("profile_url"):
        return faculty["profile_url"]
    text = quote(faculty["name"], safe="").replace("-", "%2D")
    return f"{faculty['directory_url']}#:~:text={text}"


def source_name(faculty: dict, url: str) -> str:
    if url in SOURCE_NAMES:
        return SOURCE_NAMES[url]
    if match := COLLEGE_NEW_FACULTY.match(url):
        return f"Emory College New Faculty {match.group(1)}"
    if url == faculty["profile_url"]:
        return f"{faculty['department']} faculty biography"
    if faculty["lab_url"] and url.startswith(faculty["lab_url"]) and faculty["lab_name"]:
        return faculty["lab_name"]
    return f"{faculty['name']} research website"


def to_record(faculty: dict) -> dict:
    evidence = [faculty["research_statement"], *faculty["keywords"], *faculty["status_notes"]]
    evidence = [item for item in evidence if item]
    statement = faculty["research_statement"]
    cited_url = statement["source_url"] if statement else Counter(k["source_url"] for k in faculty["keywords"]).most_common(1)[0][0]
    passages = list(dict.fromkeys(item["text"] for item in evidence if item["source_url"] == cited_url))
    # Directory and bio text were parsed from these pages, so they may be cited alongside the statement.
    if cited_url in {faculty["directory_url"], faculty.get("profile_url")}:
        passages += [p for p in faculty["directory_passages"] if p not in passages]
    if faculty.get("courses") and cited_url == faculty.get("profile_url"):
        passages.append("Courses taught: " + "; ".join(faculty["courses"]))
    keywords = [k["keyword"] for k in faculty["keywords"]]
    summary = " ".join(filter(None, [
        f"{faculty['title']}." if faculty["title"] else "",
        f"Research interests: {', '.join(keywords)}." if keywords else "",
        *(f"Note from {source_name(faculty, n['source_url'])}: {n['text']}" + ("" if n["text"].endswith(".") else ".")
          for n in faculty["status_notes"]),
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
        "contact_url": faculty.get("profile_url") or faculty["directory_url"],
        "registration_url": None,
        "lab_url": faculty["lab_url"],
        "personal_url": faculty["personal_url"],
        "profile_url": official_profile_url(faculty),
        "last_verified_at": faculty["last_verified_at"],
        "source_passages": passages,
    }
    OpportunityRecord.model_validate(record)
    return record


def merge(catalog: list[dict], new_records: list[dict], department: str) -> list[dict]:
    """Replace this department's faculty records (matched by department or id) and keep every other record."""
    new_ids = {r["id"] for r in new_records}
    others = [r for r in catalog if r["id"] not in new_ids
              and not (r["record_type"] == "faculty" and r.get("department") == department)]
    faculty = [r for r in catalog if r["record_type"] == "faculty" and r["id"] not in new_ids
               and r.get("department") != department]
    rest = [r for r in others if r["record_type"] != "faculty"]
    return sorted(faculty + new_records, key=lambda r: r["id"]) + rest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--department", required=True, help="Department key, e.g. cs or nbb.")
    parser.add_argument("--dry-run", action="store_true", help="Print records instead of writing the catalog.")
    args = parser.parse_args()
    faculty = json.loads((ROOT / f"backend/data/{args.department}_faculty.json").read_text(encoding="utf-8"))
    records = [to_record(f) for f in faculty]
    if args.dry_run:
        print(json.dumps(records, indent=2, ensure_ascii=False))
        return
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    merged = merge(catalog, records, faculty[0]["department"])
    CATALOG_PATH.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} {faculty[0]['department']} faculty records; catalog now has {len(merged)} records.")


if __name__ == "__main__":
    main()
