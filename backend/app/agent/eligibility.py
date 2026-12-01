# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Who can attend: a fixed line added to answers about events with listed limits.

The answer writer sometimes leaves out that an event is invite-only or only for
certain class years (I01 in the independent evaluation). This adds one short,
cited line for every event the answer cites whose catalog record lists such a
limit, so the student always sees it. Events with no listed limit get no line.
"""
import re

from app.models import EvidenceSnippet, OpportunityRecord, RankedRecord

EVENT_TYPES = {"academic_event", "career_event"}
# Audience values that describe everyone, which are not limits worth repeating.
OPEN_AUDIENCES = {"all students", "emory students", "students", "everyone", "open to all", "public",
                  "all emory students", "the public"}

INVITE_ONLY = re.compile(r"\binvite[- ]only\b|\binvitation[- ]only\b|\bby invitation\b", re.I)
REGISTRATION_REQUIRED = re.compile(
    r"\bregistration (?:is )?required\b|\b(?:must|need to) register\b|\brequires? (?:advance )?registration\b|"
    r"\bregistration is mandatory\b|\bsign up in advance\b", re.I)
EMPLOYER_CONFIRMS = re.compile(r"\bparticipation is confirmed by the employer\b", re.I)


def _record_text(record: OpportunityRecord) -> str:
    return " ".join([record.summary, record.source_excerpt, *record.source_passages])


def limited_audience(record: OpportunityRecord) -> list[str]:
    return [value for value in record.audience if value.strip().casefold() not in OPEN_AUDIENCES]


def eligibility_facts(record: OpportunityRecord) -> list[str]:
    """Plain-English limits stated in the catalog record, in a fixed order."""
    if record.record_type not in EVENT_TYPES:
        return []
    text = _record_text(record)
    facts = []
    audience = limited_audience(record)
    if INVITE_ONLY.search(text):
        facts.append("invite-only" + (f", for {'; '.join(audience)}" if audience else ""))
    elif audience:
        facts.append(f"for {'; '.join(audience)}")
    if EMPLOYER_CONFIRMS.search(text):
        facts.append("the employer confirms who can take part")
    if REGISTRATION_REQUIRED.search(text):
        facts.append("registration is required")
    return facts


def sentence(title: str, facts: list[str]) -> str:
    """'SMBC workshop is invite-only, for sophomores, and the employer confirms who can take part.'"""
    audience = [f for f in facts if f.startswith(("invite-only", "for "))]
    clauses = [f for f in facts if f not in audience]
    if audience:
        text = f"{title} is {audience[0]}"
        if clauses:
            text += ", and " + " and ".join(clauses)
    else:
        text = f"{title}: " + " and ".join(clauses)
    return text + "."


CLASS_WORDS = ("first-year", "first year", "freshm", "sophomore", "junior", "senior", "undergrad", "graduate student",
               "master", "bachelor", "prospective", "phd", "doctoral")


def _already_stated(answer: str, record: OpportunityRecord, facts: list[str]) -> bool:
    """True when the answer itself already says every limit for this record.

    Only distinctive words count: class years and degree levels, not 'students' or dates.
    """
    text = answer.casefold().replace("–", "-")
    needed = []
    if any(fact.startswith("invite-only") for fact in facts):
        needed.append(r"invit")
    for value in limited_audience(record):
        words = [word for word in CLASS_WORDS if word in value.casefold()]
        if not words:
            return False
        needed.extend(re.escape(word) for word in words)
    if "registration is required" in facts:
        needed.append(r"regist(?:er|ration)")
    return bool(needed) and all(re.search(pattern, text) for pattern in needed)


def add_eligibility(answer: str, records: list[RankedRecord], evidence: list[EvidenceSnippet],
                    cited_ids: list[str], chinese: bool = False) -> str:
    """Append one cited line per cited event with listed limits: 'Who can attend', or 'Registration' when
    signing up is the only limit."""
    by_id = {result.record.id: result.record for result in records}
    lines = []
    for record_id in cited_ids:
        record = by_id.get(record_id)
        if record is None:
            continue
        facts = eligibility_facts(record)
        snippet = next((s for s in evidence if s.record_id == record_id), None)
        if not facts or snippet is None or _already_stated(answer, record, facts):
            continue
        cite = f"[{snippet.citation}]({snippet.source_url})"
        if facts == ["registration is required"]:
            # No limit on who can come, only a sign-up step: label it as registration.
            lines.append(f"- **报名**：{record.title}需要报名（以目录列出的为准）。{cite}" if chinese
                         else f"- **Registration**: {record.title} requires registration. {cite}")
        elif chinese:
            lines.append(f"- **参加资格**：{record.title}：{'，'.join(facts)}（以目录列出的为准）。{cite}")
        else:
            lines.append(f"- **Who can attend**: {sentence(record.title, facts)} {cite}")
    return answer if not lines else answer.rstrip() + "\n\n" + "\n".join(lines)
