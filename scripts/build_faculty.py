# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Build backend/data/<dept>_faculty.json from a department directory plus hand-curated research data.

Usage:
    PYTHONPATH=backend .venv/bin/python scripts/build_faculty.py --department cs
    PYTHONPATH=backend .venv/bin/python scripts/build_faculty.py --department nbb

Identity, rank, office and official bio text come from the department's faculty directory.
Links, research areas, keywords and notes come from backend/data/curation/<dept>_faculty_curation.json.
Every evidence quote is checked against its live source page; the build fails if any quote
is missing, so a changed page surfaces as an error instead of an unsupported keyword.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "backend/data"
USER_AGENT = "Mozilla/5.0 (EmoryCompass catalog ingestion)"

RANKS = ["Assistant Teaching Professor", "Associate Teaching Professor", "Teaching Professor",
         "Acting Associate Professor", "Assistant Professor", "Associate Professor", "Professor"]
ADMIN_ROLES = {
    r"Director of Undergraduate Research": "Director of Undergraduate Research (DUR)",
    r"Director Of Undergraduate Studies": "Director of Undergraduate Studies (DUS)",
    r"Director of Undergraduate Studies": "Director of Undergraduate Studies (DUS)",
    r"Director of Graduate Studies CS MS": "Director of Graduate Studies, CS MS",
    r"Director of Graduate Studies, PhD Program": "Director of Graduate Studies, PhD Program",
    r"Director of Neuroethics": "Director of Neuroethics",
    r"Program Director": "Program Director",
    r"Department Chair": "Department Chair",
    r"Chairman": "Department Chair",
    r"Senior Associate Dean": "Senior Associate Dean, Emory College",
    r"Winship Research Professor": "Winship Research Professor",
}
SKIP_SECTIONS = {"education", "recent publications", "publications", "sample publications", "office hours",
                 "portfolio", "teaching", "contact information", "service", "research area",
                 "graduate program affiliation"}
HEADINGS = {"h2", "h3", "h4"}
COURSE_CODE = re.compile(r"^(?:Fall and Spring - )?[A-Z]{2,8} \d{3}")
LINK_LABELS = re.compile(r"^(google scholar( profile)?|personal website|publications|github|lab/group website)$", re.I)


def clean(text: str) -> str:
    return " ".join(text.replace("​", " ").replace("\xa0", " ").split())


def normalize(text: str) -> str:
    """Comparison form: unify quotes/dashes/spacing so typography does not break evidence checks."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"',
                                         "–": "-", "—": "-", "​": " "}))
    text = " ".join(text.split())
    text = re.sub(r"\s+([.,;:!?)\]])", r"\1", text)
    return re.sub(r"([(\[])\s+", r"\1", text).lower()


@lru_cache(maxsize=None)
def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(request, timeout=30).read().decode("utf-8", "ignore")


@lru_cache(maxsize=None)
def page_text(url: str) -> str:
    return normalize(BeautifulSoup(fetch(url), "html.parser").get_text(" "))


def slug(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def section_lines(heading) -> list[str]:
    """Lines between a heading and the next one; courses may be <li>s, <br>-separated, or bare text."""
    lines = []
    for sibling in heading.next_siblings:
        if getattr(sibling, "name", None) in HEADINGS:
            break
        text = sibling.get_text("\n") if hasattr(sibling, "get_text") else str(sibling)
        lines += [clean(line) for line in text.split("\n") if clean(line)]
    return lines


def sectioned_text(container) -> tuple[list[str], list[str]]:
    """Split a bio into research passages and taught courses, skipping education/contact sections."""
    for nav in container.select("nav, .breadcrumb"):
        nav.decompose()
    passages, courses, section = [], [], ""
    for el in container.find_all([*HEADINGS, "p", "li"]):
        text = clean(el.get_text(" "))
        if el.name in HEADINGS:
            section = text.lower().rstrip(":")
            if section == "teaching":
                courses += [line for line in section_lines(el) if COURSE_CODE.match(line)]
        elif (text and section not in SKIP_SECTIONS and not LINK_LABELS.match(text)
              and len(text) >= 15 and text not in passages):
            passages.append(text)
    return passages, courses


def parse_cs_directory(directory_url: str) -> list[dict]:
    """CS lists core faculty on one page; each bio lives in a modal on that page."""
    soup = BeautifulSoup(fetch(directory_url), "html.parser")
    people = []
    for card in soup.select("div.card-contact"):
        if "core" not in json.loads(card.get("data-tags", "[]")):
            continue
        link = card.select_one(".card__titles a")
        office = card.select_one(".contact__office")
        email = card.select_one(".contact__email a")
        modal = soup.find(id=link["href"][1:]) if link and link.get("href", "").startswith("#") else None
        areas, passages, scholar = "", [], None
        if modal is not None:
            scholar = next((a["href"] for a in modal.find_all("a", href=True) if "scholar.google" in a["href"]), None)
            body = modal.select_one("#modal-column") or modal
            box = body.select_one(".bg-primary")
            if box is not None:
                areas = clean(" ".join(p.get_text(" ") for p in box.find_all(["p", "li"])))
                box.extract()
            passages, _ = sectioned_text(body)
        people.append({
            "name": clean(card.select_one("h5").get_text()),
            "role": clean(card.select_one("h6").get_text()) if card.select_one("h6") else "",
            "office": clean(office.get_text()) if office else None,
            "email": clean(email.get_text()) if email else None,
            "scholar_url": scholar,
            "profile_url": None,
            "directory_areas": areas,
            "directory_passages": passages,
            "courses": [],
        })
    return people


def parse_nbb_directory(directory_url: str) -> list[dict]:
    """NBB lists primary-appointment faculty on one page and links each to a separate bio page."""
    soup = BeautifulSoup(fetch(directory_url), "html.parser")
    people = []
    for card in soup.select("div.card-contact"):
        role = clean(card.select_one("h6").get_text()) if card.select_one("h6") else ""
        if "faculty" not in json.loads(card.get("data-tags", "[]")) or "Retired" in role:
            continue
        link = card.select_one(".card__titles a")
        office = card.select_one(".contact__office")
        email = card.select_one(".contact__email a")
        profile_url = urllib.parse.urljoin(directory_url, link["href"])
        bio = BeautifulSoup(fetch(profile_url), "html.parser")
        main = bio.select_one("main") or bio.body
        passages, courses = sectioned_text(main)
        scholar = next((a["href"] for a in main.find_all("a", href=True) if "scholar.google" in a["href"]), None)
        people.append({
            "name": clean(card.select_one("h5").get_text()),
            "role": role.replace(" | ", ", "),
            "office": clean(office.get_text()) if office else None,
            "email": clean(email.get_text()) if email else None,
            "scholar_url": scholar,
            "profile_url": profile_url,
            "directory_areas": "",
            "directory_passages": passages,
            "courses": courses,
        })
    return people


def parse_biology_directory(directory_url: str) -> list[dict]:
    """Biology links each card to a bio page whose heading lists the title, then any extra roles."""
    soup = BeautifulSoup(fetch(directory_url), "html.parser")
    people = []
    for card in soup.select("div.card-contact"):
        if "faculty" not in json.loads(card.get("data-tags", "[]")):
            continue
        link = card.select_one(".card__titles a")
        office = card.select_one(".contact__office")
        email = card.select_one(".contact__email a")
        profile_url = urllib.parse.urljoin(directory_url, link["href"])
        bio = BeautifulSoup(fetch(profile_url), "html.parser")
        main = bio.select_one("main") or bio.body
        titles = [clean(s.get_text()) for s in main.select("h1 small")]
        areas_heading = next((h for h in main.find_all(HEADINGS) if clean(h.get_text()).lower() == "research area"), None)
        areas = "; ".join(section_lines(areas_heading)) if areas_heading else ""
        passages, courses = sectioned_text(main)
        scholar = next((a["href"] for a in main.find_all("a", href=True) if "scholar.google" in a["href"]), None)
        people.append({
            "name": clean(card.select_one("h5").get_text()),
            "role": ", ".join(titles) or (clean(card.select_one("h6").get_text()) if card.select_one("h6") else ""),
            "admin_roles": titles[1:],
            "office": clean(office.get_text()) if office else None,
            "email": clean(email.get_text()) if email else None,
            "scholar_url": scholar,
            "profile_url": profile_url,
            "directory_areas": areas,
            "directory_passages": passages,
            "courses": courses,
        })
    return people


def parse_dds_directory(directory_url: str) -> list[dict]:
    """DDS links core faculty to bio pages built from heading/description blocks (text is not in <p>s)."""
    soup = BeautifulSoup(fetch(directory_url), "html.parser")
    people = []
    for card in soup.select("div.card-contact"):
        if "core" not in json.loads(card.get("data-tags", "[]")):
            continue
        link = card.select_one(".card__titles a")
        office = card.select_one(".contact__office")
        email = card.select_one(".contact__email a")
        profile_url = urllib.parse.urljoin(directory_url, link["href"])
        bio = BeautifulSoup(fetch(profile_url), "html.parser")
        titles = [clean(s.get_text()).replace(" | ", ", ") for s in bio.select("main h1 small")]
        passages, courses, areas = [], [], ""
        for heading in bio.select('[id$="-heading"]'):
            section = clean(heading.get_text()).lower()
            block = bio.find(id=heading["id"][: -len("-heading")] + "-description")
            if block is None:
                continue
            lines = [clean(line) for line in block.get_text("\n").split("\n") if clean(line)]
            if section == "teaching":
                courses += [line for line in lines if COURSE_CODE.match(line)]
            elif section.startswith("research"):
                areas = clean(block.get_text(" "))
                passages.append(areas)
            elif section not in SKIP_SECTIONS and "publication" not in section and lines:
                passages.append(clean(block.get_text(" ")))
        people.append({
            "name": clean(card.select_one("h5").get_text()),
            "role": "; ".join(titles),
            "admin_roles": [t.split(",")[0] for t in titles if not any(r in t.split(",")[0] for r in RANKS)
                            and not t.startswith("Secondary Appointment")],
            "office": clean(office.get_text()) if office else None,
            "email": clean(email.get_text()) if email else None,
            "scholar_url": None,
            "profile_url": profile_url,
            "directory_areas": areas,
            "directory_passages": [p for p in passages if len(p) >= 15],
            "courses": list(dict.fromkeys(courses)),
        })
    return people


def parse_chemistry_directory(directory_url: str) -> list[dict]:
    """Chemistry keeps everyone on one page; each modal has a tagline (h4) and a keyword line (h6)."""
    soup = BeautifulSoup(fetch(directory_url), "html.parser")
    people = []
    for card in soup.select("div.card-contact"):
        tags = json.loads(card.get("data-tags", "[]"))
        if "Faculty" not in tags or "Emeritus" in tags:
            continue
        link = card.select_one(".card__titles a")
        office = card.select_one(".contact__office")
        email = card.select_one(".contact__email a")
        modal = soup.find(id=link["href"][1:])
        titles = [clean(s.get_text()) for s in modal.select("h1 small")]
        body = modal.select_one("#modal-column") or modal
        tagline = clean(body.find("h4").get_text()) if body.find("h4") else ""
        keywords = clean(body.find("h6").get_text()) if body.find("h6") else ""
        people.append({
            "name": clean(card.select_one("h5").get_text()),
            "role": ", ".join(titles),
            # Titles without a rank are roles ("Chair", "Director of Undergraduate Studies").
            "admin_roles": [t for t in titles if not any(r in t for r in RANKS)],
            "office": clean(office.get_text()) if office else None,
            "email": clean(email.get_text()) if email else None,
            "scholar_url": None,
            "profile_url": None,
            "directory_areas": keywords,
            "directory_passages": [p for p in (tagline, keywords) if p],
            "courses": [],
        })
    return people


DEPARTMENTS = {
    "cs": {
        "name": "Computer Science",
        "registry_id": "CS-01",
        "directory_url": "https://computerscience.emory.edu/people/index.html",
        "parser": parse_cs_directory,
    },
    "nbb": {
        "name": "Neuroscience and Behavioral Biology",
        "registry_id": "NBB-01",
        "directory_url": "https://nbb.emory.edu/people/index.html",
        "parser": parse_nbb_directory,
    },
    "biology": {
        "name": "Biology",
        "registry_id": "BIO-01",
        "directory_url": "https://biology.emory.edu/people/index.html",
        "parser": parse_biology_directory,
    },
    "dds": {
        "name": "Data and Decision Sciences",
        "registry_id": "DDS-01",
        "directory_url": "https://datascience.emory.edu/people/index.html",
        "parser": parse_dds_directory,
    },
    "chemistry": {
        "name": "Chemistry",
        "registry_id": "CHEM-01",
        "directory_url": "https://chemistry.emory.edu/people/index.html",
        "parser": parse_chemistry_directory,
    },
}


def make_resolver(sources: dict, rendered: set[str], errors: list[str]):
    def resolve(text: str, key: str, label: str) -> dict:
        if key not in sources:
            errors.append(f"{label}: unknown source key {key!r}")
            return {"text": text, "source_url": None, "check": "unknown source"}
        url = sources[key]
        if url in rendered:
            status = "manual"
        else:
            try:
                status = "verified" if normalize(text) in page_text(url) else "missing"
            except Exception as exc:  # network errors are reported with the quote
                status = f"unreachable: {exc}"
            if status != "verified":
                errors.append(f"{label}: {status} at {url}: {text!r}")
        return {"text": text, "source_url": url, "check": status}

    return resolve


def build_person(dept: dict, directory: dict, curation: dict, entry: dict, errors: list[str]) -> dict:
    name, role = directory["name"], directory["role"]
    sources = {**curation["shared_sources"], **entry.get("sources", {})}
    if directory["profile_url"]:
        sources.setdefault("bio", directory["profile_url"])
    resolve = make_resolver(sources, set(curation["rendered_sources"]), errors)
    unknown = [a for a in entry["research_areas"] if a not in curation["research_area_vocabulary"]]
    if unknown:
        errors.append(f"{name}: research areas not in vocabulary: {unknown}")
    statement = entry.get("statement")
    return {
        "id": f"faculty-{slug(name)}",
        "name": name,
        "department": dept["name"],
        "title": role,
        # Named chairs ("Samuel C. Dobbs Professor of Biology") are full professors.
        "rank": next((r for segment in re.split(r"[;,]", role) for r in RANKS if r in segment), None),
        "appointment_type": "teaching" if "Teaching" in role else "tenure_track",
        "admin_roles": directory.get("admin_roles") or list(dict.fromkeys(v for k, v in ADMIN_ROLES.items() if k in role)),
        "office": directory["office"],
        "email": directory["email"],
        "directory_url": dept["directory_url"],
        # SOURCE_REGISTRY.csv row for the entry page this person was found from.
        "entry_source_id": dept["registry_id"],
        "profile_url": directory["profile_url"],
        "lab_name": entry.get("lab_name"),
        "lab_url": entry.get("lab_url"),
        "personal_url": entry.get("personal_url"),
        "scholar_url": directory["scholar_url"],
        "research_areas": entry["research_areas"],
        "directory_research_areas": directory["directory_areas"],
        "research_statement": resolve(*statement, f"{name} statement") if statement else None,
        "keywords": [{"keyword": kw, **resolve(quote, key, f"{name} keyword {kw!r}")}
                     for kw, quote, key in entry["keywords"]],
        "secondary_appointments": [resolve(t, k, f"{name} appointment") for t, k in entry.get("secondary_appointments", [])],
        "student_notes": [resolve(t, k, f"{name} student note") for t, k in entry.get("student_notes", [])],
        "status_notes": [resolve(t, k, f"{name} status note") for t, k in entry.get("status_notes", [])],
        "courses": directory["courses"],
        # Links checked and rejected (dead, private, moved), so re-checks need not search again.
        "dead_links": entry.get("dead_links", []),
        "directory_passages": directory["directory_passages"],
        "last_verified_at": curation["verified_on"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--department", required=True, choices=sorted(DEPARTMENTS))
    args = parser.parse_args()
    dept = DEPARTMENTS[args.department]
    curation_path = DATA_DIR / f"curation/{args.department}_faculty_curation.json"
    output_path = DATA_DIR / f"{args.department}_faculty.json"
    curation = json.loads(curation_path.read_text(encoding="utf-8"))
    # People listed on the directory but deliberately left out (e.g. visiting, or recorded under another department).
    excluded = curation.get("excluded", {})
    listed = dept["parser"](dept["directory_url"])
    directory = [p for p in listed if p["name"] not in excluded]
    curated = curation["faculty"]
    names = {p["name"] for p in directory}
    missing, extra = sorted(names - curated.keys()), sorted(curated.keys() - names)
    stale_exclusions = sorted(excluded.keys() - {p["name"] for p in listed})
    if missing or extra or stale_exclusions:
        sys.exit(f"Directory and curation disagree. Not curated: {missing}. No longer listed: {extra}. "
                 f"Excluded but not listed: {stale_exclusions}.")
    errors: list[str] = []
    faculty = sorted((build_person(dept, p, curation, curated[p["name"]], errors) for p in directory),
                     key=lambda f: f["id"])
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(f"{len(errors)} evidence checks failed; fix the curation file and re-run.")
    manual = sum(item["check"] == "manual" for f in faculty
                 for item in [f["research_statement"] or {}, *f["keywords"], *f["student_notes"]] if item)
    output_path.write_text(json.dumps(faculty, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(faculty)} faculty to {output_path.relative_to(ROOT)} "
          f"({sum(len(f['keywords']) for f in faculty)} keywords; {manual} quotes from JS pages need manual checks).")


if __name__ == "__main__":
    main()
