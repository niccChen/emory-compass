# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import json
from pathlib import Path

from scripts_path import build_sources


ROOT = Path(__file__).resolve().parents[1]


def test_every_faculty_link_and_citation_has_a_source():
    sources = json.loads((ROOT / "backend/data/sources.json").read_text(encoding="utf-8"))
    known = {build_sources.normalize_url(s["url"]) for s in sources}
    ids = [s["id"] for s in sources]
    assert len(ids) == len(set(ids))
    catalog = json.loads((ROOT / "backend/data/seed_catalog.json").read_text(encoding="utf-8"))
    missing = []
    for record in catalog:
        if record["record_type"] != "faculty":
            continue
        for field in ("source_url", "lab_url", "personal_url", "profile_url"):
            if record.get(field) and build_sources.normalize_url(record[field]) not in known:
                missing.append((record["id"], field, record[field]))
    assert not missing


def test_evidence_pages_trace_to_registry_entry_points():
    sources = json.loads((ROOT / "backend/data/sources.json").read_text(encoding="utf-8"))
    entry_ids = {s["id"] for s in sources if s["layer"] == "entry_point"}
    for page in (s for s in sources if s["layer"] == "evidence_page"):
        assert page["entry_source_ids"] and set(page["entry_source_ids"]) <= entry_ids
        assert page["used_by"]


def test_event_and_resource_source_pages_are_registered_for_publication():
    sources = json.loads((ROOT / "backend/data/sources.json").read_text())
    known = {build_sources.normalize_url(source["url"]) for source in sources}
    catalog = json.loads((ROOT / "backend/data/seed_catalog.json").read_text())
    assert all(build_sources.normalize_url(record["source_url"]) in known for record in catalog)
