"""Build backend/data/cs_faculty.json from the CS directory plus hand-curated research data.

Usage:
    PYTHONPATH=backend .venv/bin/python scripts/build_cs_faculty.py

Identity, rank, office and directory bio come from the official CS directory. Links,
research areas, keywords and notes come from backend/data/curation/cs_faculty_curation.json.
Every evidence quote is checked against its live source page; the build fails if any quote
is missing, so a changed page surfaces as an error instead of an unsupported keyword.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
import urllib.request
from functools import lru_cache
from pathlib import Path

from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
CURATION_PATH = ROOT / "backend/data/curation/cs_faculty_curation.json"
OUTPUT_PATH = ROOT / "backend/data/cs_faculty.json"
DIRECTORY_URL = "https://computerscience.emory.edu/people/index.html"
DEPARTMENT = "Computer Science"
USER_AGENT = "Mozilla/5.0 (EmoryCompass catalog ingestion)"

RANKS = ["Assistant Teaching Professor", "Associate Teaching Professor", "Teaching Professor",
         "Acting Associate Professor", "Assistant Professor", "Associate Professor", "Professor"]
ADMIN_ROLES = {
    r"Director of Undergraduate Research": "Director of Undergraduate Research (DUR)",
    r"Director Of Undergraduate Studies": "Director of Undergraduate Studies (DUS)",
    r"Director of Graduate Studies CS MS": "Director of Graduate Studies, CS MS",
    r"Director of Graduate Studies, PhD Program": "Director of Graduate Studies, PhD Program",
    r"Department Chair": "Department Chair",
    r"Winship Research Professor": "Winship Research Professor",
}
SKIP_SECTIONS = {"education", "recent publications", "publications", "office hours", "portfolio"}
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


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(request, timeout=30).read().decode("utf-8", "ignore")


@lru_cache(maxsize=None)
def page_text(url: str) -> str:
    return normalize(BeautifulSoup(fetch(url), "html.parser").get_text(" "))


def slug(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def parse_directory(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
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
            section = ""
            for el in body.find_all(["h4", "p", "li"]):
                text = clean(el.get_text(" "))
                if el.name == "h4":
                    section = text.lower().rstrip(":")
                elif (text and section not in SKIP_SECTIONS and not LINK_LABELS.match(text)
                      and len(text) >= 15 and text not in passages):
                    passages.append(text)
        people.append({
            "name": clean(card.select_one("h5").get_text()),
            "role": clean(card.select_one("h6").get_text()) if card.select_one("h6") else "",
            "office": clean(office.get_text()) if office else None,
            "email": clean(email.get_text()) if email else None,
            "scholar_url": scholar,
            "directory_areas": areas,
            "directory_passages": passages,
        })
    return people


class EvidenceError(Exception):
    pass


def make_resolver(curation: dict, person: dict, rendered: set[str], errors: list[str]):
    sources = {**curation["shared_sources"], **person.get("sources", {})}

    def resolve(text: str, key: str, label: str) -> dict:
        if key not in sources:
            raise EvidenceError(f"unknown source key {key!r}")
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


def build_person(directory: dict, curation: dict, entry: dict, rendered: set[str], errors: list[str]) -> dict:
    name, role = directory["name"], directory["role"]
    resolve = make_resolver(curation, entry, rendered, errors)
    vocabulary = set(curation["research_area_vocabulary"])
    unknown = [a for a in entry["research_areas"] if a not in vocabulary]
    if unknown:
        errors.append(f"{name}: research areas not in vocabulary: {unknown}")
    statement = entry.get("statement")
    return {
        "id": f"faculty-{slug(name)}",
        "name": name,
        "department": DEPARTMENT,
        "title": role,
        "rank": next((r for r in RANKS if role.startswith(r)), None),
        "appointment_type": "teaching" if "Teaching" in role else "tenure_track",
        "admin_roles": [v for k, v in ADMIN_ROLES.items() if k in role],
        "office": directory["office"],
        "email": directory["email"],
        "directory_url": DIRECTORY_URL,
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
        "directory_passages": directory["directory_passages"],
        "last_verified_at": curation["verified_on"],
    }


def main() -> None:
    curation = json.loads(CURATION_PATH.read_text(encoding="utf-8"))
    directory = parse_directory(fetch(DIRECTORY_URL))
    curated = curation["faculty"]
    names = {p["name"] for p in directory}
    missing = sorted(names - curated.keys())
    extra = sorted(curated.keys() - names)
    if missing or extra:
        sys.exit(f"Directory and curation disagree. Not curated: {missing}. No longer listed: {extra}.")
    rendered = set(curation["rendered_sources"])
    errors: list[str] = []
    faculty = sorted((build_person(p, curation, curated[p["name"]], rendered, errors) for p in directory),
                     key=lambda f: f["id"])
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(f"{len(errors)} evidence checks failed; fix the curation file and re-run.")
    manual = sum(item["check"] == "manual" for f in faculty
                 for item in [f["research_statement"] or {}, *f["keywords"], *f["student_notes"]] if item)
    OUTPUT_PATH.write_text(json.dumps(faculty, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(faculty)} faculty to {OUTPUT_PATH.relative_to(ROOT)} "
          f"({sum(len(f['keywords']) for f in faculty)} keywords; {manual} quotes from JS pages need manual checks).")


if __name__ == "__main__":
    main()
