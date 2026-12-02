# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Materialize explicitly reviewed labels, never infer relevance from retrieval scores."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


CS = "Computer Science"
BIO = "Biology"
DDS = "Data and Decision Sciences"
DIRECTORY = "https://computerscience.emory.edu/people/index.html"
AIMS = "https://cs.emory.edu/site/aims/publications.html"

# Each entry was selected by reading the archived primary pages, not from results.
GOLD = {
    "S01": ["youngjoong-kwon"], "S02": ["kristin-williams"],
    "S03": ["sandeep-soni"], "S04": ["jaap-de-roode"],
    "S05": ["resource-resume-guide"], "S06": ["resource-handshake-events"],
    "S07": [], "S08": [], "S09": [],
    "S10": ["kristin-williams", "eugenia-rho", "dishita-turakhia"],
    "S11": ["youngjoong-kwon"], "S12": ["jaap-de-roode"],
    "S13": ["nic-vega"], "S14": ["dieter-jaeger"],
    "S15": ["li-xiong", "kai-shu", "carl-yang", "joyce-ho"],
    "S16": ["eugene-agichtein", "carl-yang", "li-xiong"],
    "S17": ["jinho-choi", "eugene-agichtein", "eugenia-rho", "joyce-ho"],
    "S18": ["kristin-williams", "eugenia-rho", "dishita-turakhia"],
    "S19": [], "S20": ["bruce-levin", "nic-vega"],
    "S21": [], "S22": [], "S23": ["resource-handshake-events"],
    "S24": ["youngjoong-kwon"],
}
PARTIAL = {
    "S03": ["clifford-carrubba", "lauren-klein", "jo-guldi"],
    "S04": ["nicole-gerardo", "dave-civitello"],
    "S12": ["nicole-gerardo", "dave-civitello"],
    "S13": ["bruce-levin", "steven-l-hernault", "levi-morran"],
    "S15": ["wei-jin", "vaidy-sunderam"],
    "S17": ["ali-emami", "temiloluwa-prioleau", "davide-fossati", "kai-shu"],
    "S18": ["yolanda-rankin", "temiloluwa-prioleau", "emily-wall"],
    "S10": ["yolanda-rankin", "temiloluwa-prioleau", "emily-wall"],
    "S24": ["dishita-turakhia"],
}
EXTRA = {
    "joyce-ho": ["https://joyceho.github.io/publications/", AIMS,
                 "https://arxiv.org/abs/1908.09888", "https://aclanthology.org/2021.naacl-main.246/"],
    "li-xiong": [AIMS, "https://www.cs.emory.edu/~lxiong/"],
    "vaidy-sunderam": [AIMS], "wei-jin": ["https://www.cs.emory.edu/site/aims/"],
    "emily-wall": ["https://emilywall.github.io/publications.html"],
    "ali-emami": ["https://ah-lab.t-prioleau.com/projects/health-data-question-answering"],
    "temiloluwa-prioleau": ["https://ah-lab.t-prioleau.com/projects/health-data-question-answering"],
    "eugene-agichtein": ["https://www.cs.emory.edu/~eugene/", "https://www.agichtein.net/"],
}


def faculty_ids(names):
    return [n if n.startswith("resource-") else "faculty-" + n for n in names]


def build(catalog_path, suite_path, notes_path, archive, output):
    catalog = json.loads(catalog_path.read_text())
    suite = json.loads(suite_path.read_text())
    notes = {}
    for line in notes_path.read_text().splitlines():
        if line and not line.startswith("#"):
            rid, note = line.split(" | ", 1)
            if rid in notes:
                raise ValueError("Duplicate manual review")
            notes[rid] = note
    sources = {}
    for path in sorted(archive.rglob("manifest.json")):
        manifest = json.loads(path.read_text())
        for url, row in manifest.get("sources", manifest).items():
            row = dict(row)
            if row.get("text_path"):
                text_path = path.parent / row["text_path"]
                if digest(text_path) != row["text_sha256"]:
                    raise ValueError("Source archive checksum mismatch")
                row["text_path"] = str(text_path.relative_to(archive))
            # The supplement retains modal biographies omitted by the first collector.
            sources[url] = {k: v for k, v in row.items() if k != "links"}
    records = {}
    for r in catalog:
        short = r["id"].removeprefix("faculty-")
        urls = [r["source_url"]]
        if r.get("department") == CS:
            urls += [DIRECTORY] + EXTRA.get(short, [])
        if short in notes:
            note = notes[short]
        elif r["record_type"] == "faculty":
            note = "Structural exclusion: frozen primary department is outside CS/Biology/DDS. No research-topic judgment made."
        elif r["record_type"].endswith("event"):
            note = "Frozen event ends before evaluation as_of. Current source may list other, unindexed events; those are not this record."
        elif r["id"] == "resource-resume-guide":
            note = "CPD page provides resume formatting and section guidance, explicitly including internship applications."
        else:
            note = "CPD guide explicitly explains Handshake event browsing and Register/RSVP steps; not resume-writing guidance."
        records[r["id"]] = {"title": r["title"], "department": r.get("department"),
                             "note": note, "sources": list(dict.fromkeys(u for u in urls if u in sources))}
    expected = {r["id"].removeprefix("faculty-") for r in catalog if r.get("department") in {CS, BIO, DDS}}
    if set(notes) != expected:
        raise ValueError(f"Manual review coverage mismatch: {set(notes) ^ expected}")
    cases = []
    for case in suite["cases"]:
        cid = case["id"]
        dept = DDS if cid == "S03" else BIO if cid in {"S04", "S12", "S13", "S14", "S20"} else CS
        types = ["career_resource"] if cid in {"S05", "S06", "S23"} else ["career_event"] if cid == "S07" else ["academic_event"] if cid == "S22" else ["faculty"]
        positives, partial = faculty_ids(GOLD[cid]), faculty_ids(PARTIAL.get(cid, []))
        scope = [r["id"] for r in catalog if r["record_type"] in types and (types != ["faculty"] or r.get("department") == dept)]
        judgments = {}
        for r in catalog:
            rid = r["id"]
            if rid not in scope:
                label = "structural_exclusion"
            elif cid == "S08":
                label = "unknown"
            elif cid == "S09":
                label = "context_selection"
            elif cid in {"S11", "S20"} and rid not in positives:
                label = "unknown"
            elif rid in positives:
                label = "relevant"
            elif rid in partial:
                label = "partial"
            elif cid in {"S07", "S22"}:
                label = "expired_in_frozen_catalog"
            else:
                label = "no_documented_full_match"
            judgments[rid] = label
        rule = "previous_first_two" if cid == "S09" else "previous_intersection" if cid in {"S10", "S11", "S19", "S20"} else "static"
        cases.append({"id": cid, "query": case["query"], "category": case["category"],
                      "gold_ids": positives, "scope_ids": scope, "rule": rule,
                      "complete_within_reviewed_sources": cid not in {"S08", "S11", "S20"},
                      "judgments": judgments})
    result = {
        "version": "official-source-review-2026-10-21-v1",
        "reviewer": "Codex AI source review; not independent human annotation",
        "catalog_sha256": digest(catalog_path), "suite_sha256": digest(suite_path),
        "manual_notes_sha256": digest(notes_path), "top_k": 5, "as_of": suite["as_of"],
        "scope": "All 141 frozen records screened by type/primary department; all 93 CS/Biology/DDS faculty reviewed against the enumerated primary-source evidence pool. Completeness is bounded to these archived sources, not all work on the internet or all Emory affiliates.",
        "relevance_rule": "All explicit query constraints required. Research biographies, projects and attributed publications count; venue names, incidental bibliography matches and generic ML/HCI alone do not. Conversational AI requires dialogue/interaction evidence, not generic QA alone. Partial matches receive binary relevance 0. No documented full match means not established in this evidence pool, not a claim of real-world nonexistence.",
        "limitations": ["Development cases reused after agent tuning; not held-out or blinded.",
                       "Sources reviewed on 2026-10-21; frozen event comparison remains 2026-10-20.",
                       "S08 recruiting/experience eligibility is unresolved and excluded, not labeled a verified empty gold.",
                       "S11/S20 lab-link gold is complete only if the actual setup working set contains no unreviewed lab-link records.",
                       "Primary-department scope does not exhaust cross-appointments.",
                       "An inaccessible personal site can use an official department biography; missing detail may still hide additional work."],
        "records": records, "sources": sources, "cases": cases,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as f:
        f.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ["catalog", "suite", "notes", "archive", "output"]:
        p.add_argument(name, type=Path)
    a = p.parse_args()
    build(a.catalog, a.suite, a.notes, a.archive, a.output)
