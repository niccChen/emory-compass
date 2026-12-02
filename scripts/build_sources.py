# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Build backend/data/sources.json: every source the catalog relies on, in two layers.

Usage:
    PYTHONPATH=backend .venv/bin/python scripts/build_sources.py

1. Entry points come from docs/SOURCE_REGISTRY.csv, the hand-maintained list of where to look,
   how often to re-check, and what to watch for.
2. Evidence pages are generated from backend/data/<dept>_faculty.json: every bio, lab, personal
   or news page that a faculty link or evidence quote points at, linked back to the entry point
   the person was found from. Rejected links (dead, private, moved) are kept with their status
   so re-checks do not repeat the search.

The CSV stays the short, human-edited list; evidence pages are never added to it by hand.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs/SOURCE_REGISTRY.csv"
OUTPUT_PATH = ROOT / "backend/data/sources.json"
DEPARTMENTS = ["cs", "nbb", "biology", "chemistry", "dds"]


def normalize_url(url: str) -> str:
    """Compare URLs without text fragments, trailing slashes or scheme differences."""
    url = url.split("#", 1)[0].rstrip("/")
    return url.replace("http://", "https://", 1)


def evidence_id(url: str) -> str:
    return "WEB-" + hashlib.sha1(normalize_url(url).encode()).hexdigest()[:10]


def load_entry_points() -> dict[str, dict]:
    entries = {}
    for row in csv.DictReader(REGISTRY_PATH.open(encoding="utf-8-sig")):
        checked = datetime.strptime(row["Last checked"], "%Y/%m/%d").date().isoformat()
        entries[normalize_url(row["Official URL"])] = {
            "id": row["Source ID"],
            "layer": "entry_point",
            "kind": row["Category"],
            "name": row["Source name"],
            "unit": row["Source group / Unit"],
            "url": row["Official URL"],
            "status": "ok",
            "check_method": "registry_review",
            "last_checked": checked,
            "recheck_interval_days": int(row["Suggested re-check interval (days)"]),
            "check_scope": row["Check scope"],
            "notes": row["Notes"],
            "also_relevant_to": [v.strip() for v in row["Also relevant to"].split(";") if v.strip()],
            "affiliation_basis": row["Affiliation / classification basis"],
            "affiliation_evidence_url": row["Affiliation evidence URL"],
        }
    return entries


def page_kind(url: str, faculty: dict) -> str:
    host = urlparse(url).netloc
    for field, kind in (("profile_url", "faculty_profile"), ("lab_url", "lab_site"), ("personal_url", "personal_site")):
        link = faculty.get(field)
        if link and normalize_url(url) == normalize_url(link):
            return kind
    for field, kind in (("lab_url", "lab_site"), ("personal_url", "personal_site")):
        link = faculty.get(field)
        if link and host == urlparse(link).netloc:
            return kind
    if host == "college.emory.edu" and "/stories/" in url:
        return "news"
    return "official_page" if host.endswith("emory.edu") else "other_page"


def main() -> None:
    entries = load_entry_points()
    pages: dict[str, dict] = {}
    uses: dict[str, list] = defaultdict(list)

    def touch(url: str, faculty: dict, use: str, check: str) -> None:
        key = normalize_url(url)
        uses[key].append({"faculty_id": faculty["id"], "use": use})
        if key in entries:
            return
        page = pages.setdefault(key, {
            "id": evidence_id(url),
            "layer": "evidence_page",
            "kind": page_kind(url, faculty),
            "url": url.split("#", 1)[0],
            "status": "ok",
            "entry_source_ids": [],
            "check_method": check,
            "last_checked": faculty["last_verified_at"],
        })
        if faculty["entry_source_id"] not in page["entry_source_ids"]:
            page["entry_source_ids"].append(faculty["entry_source_id"])
        # A quote checked by the build script outranks a browser check, which outranks a link check.
        order = ["link_checked", "quote_browser", "quote_script"]
        if order.index(check) > order.index(page["check_method"]):
            page["check_method"] = check

    for dept in DEPARTMENTS:
        for faculty in json.loads((ROOT / f"backend/data/{dept}_faculty.json").read_text(encoding="utf-8")):
            if faculty["entry_source_id"] not in {e["id"] for e in entries.values()}:
                raise SystemExit(f"{faculty['name']}: entry source {faculty['entry_source_id']} is not in the registry.")
            items = [("statement", faculty["research_statement"]),
                     *(("keyword", k) for k in faculty["keywords"]),
                     *(("student_note", n) for n in faculty["student_notes"]),
                     *(("status_note", n) for n in faculty["status_notes"]),
                     *(("appointment", n) for n in faculty["secondary_appointments"])]
            for use, item in items:
                if item:
                    touch(item["source_url"], faculty, use,
                          "quote_script" if item["check"] == "verified" else "quote_browser")
            for field in ("profile_url", "lab_url", "personal_url"):
                if faculty.get(field):
                    touch(faculty[field], faculty, field.removesuffix("_url") + "_link", "link_checked")
            for dead in faculty["dead_links"]:
                key = normalize_url(dead["url"])
                uses[key].append({"faculty_id": faculty["id"], "use": "rejected_link"})
                pages[key] = {
                    "id": evidence_id(dead["url"]), "layer": "evidence_page", "kind": "rejected_link",
                    "url": dead["url"], "status": dead["status"], "note": dead["note"],
                    "entry_source_ids": [faculty["entry_source_id"]], "check_method": "link_checked",
                    "last_checked": faculty["last_verified_at"],
                }

    def summarize(items: list[dict]) -> list[dict]:
        counts = Counter((u["faculty_id"], u["use"]) for u in items)
        return [{"faculty_id": f, "use": use, "count": n} for (f, use), n in sorted(counts.items())]

    sources = []
    for key, entry in entries.items():
        sources.append({**entry, "used_by": summarize(uses.get(key, []))})
    for key, page in sorted(pages.items(), key=lambda kv: kv[1]["id"]):
        sources.append({**page, "used_by": summarize(uses[key])})
    # Reviewed events/resources also cite detail pages, not just registry hubs.
    known = {normalize_url(source["url"]): source for source in sources}
    for record in json.loads((ROOT / "backend/data/seed_catalog.json").read_text(encoding="utf-8")):
        if record["record_type"] == "faculty":
            continue
        key = normalize_url(record["source_url"])
        if key in known:
            continue
        parents = [entry for root, entry in entries.items() if key.startswith(root + "/")]
        if not parents:
            raise SystemExit(f"{record['id']}: register the official source before publishing this catalog page.")
        parent = max(parents, key=lambda entry: len(entry["url"]))
        source = {"id": evidence_id(record["source_url"]), "layer": "evidence_page", "kind": record["record_type"],
                  "url": record["source_url"], "status": "ok", "check_method": "quote_browser",
                  "last_checked": record["last_verified_at"], "entry_source_ids": [parent["id"]],
                  "used_by": [{"record_id": record["id"], "use": "catalog_evidence", "count": 1}]}
        known[key] = source
        sources.append(source)
    OUTPUT_PATH.write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    evidence = [s for s in sources if s["layer"] == "evidence_page"]
    print(f"Wrote {len(sources)} sources to {OUTPUT_PATH.relative_to(ROOT)}: {len(entries)} entry points, "
          f"{len(evidence)} evidence pages ({sum(s['status'] != 'ok' for s in evidence)} rejected).")


if __name__ == "__main__":
    main()
