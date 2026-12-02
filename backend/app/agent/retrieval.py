# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import re
import unicodedata
from datetime import datetime, timezone

from app.models import OpportunityRecord, SearchFilters
from app.agent.planner import canonical_department
from app.services.lifecycle import get_current_time, get_lifecycle_status


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is",
    "of", "on", "or", "the", "to", "with", "i", "me", "find", "show", "want",
    "looking", "emory", "please", "those", "these", "which", "them",
}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def mentioned_faculty(query: str, records: list[OpportunityRecord]) -> list[OpportunityRecord]:
    """Resolve full names, first/last names and unique surnames in mention order.

    Name lookup is independent of semantic similarity: two unrelated names
    should both survive recall and relevance filtering. Ambiguous surnames do
    not resolve to an arbitrary person.
    """
    def name_tokens(text):
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        return [token for token in tokenize(re.sub(r"\([^)]*\)", " ", text)) if len(token) > 1]

    aliases: dict[str, list[OpportunityRecord]] = {}
    for record in records:
        if record.record_type != "faculty":
            continue
        parts = name_tokens(record.title)
        names = {" ".join(parts)}
        if len(parts) >= 2:
            names.add(f"{parts[0]} {parts[-1]}")
            if len(parts[-1]) >= 4:
                names.add(parts[-1])
        for name in names:
            aliases.setdefault(name, []).append(record)
    text = " ".join(name_tokens(query))
    # A surname such as Deal or Wall is often an ordinary topic word. Only use
    # short surname forms in an explicit name lookup, not in a topical sentence.
    name_request_words = STOPWORDS | {"professor", "professors", "faculty", "compare", "comparison", "vs", "versus", "dr", "prof", "tell", "about"}
    unique_surnames = {name for name, matches in aliases.items() if " " not in name and len(matches) == 1}
    surname_lookup = not (set(text.split()) - name_request_words - unique_surnames)
    mentions = []
    for name, matches in aliases.items():
        if len(matches) == 1 and name:
            if " " not in name and not surname_lookup and not re.search(r"\b(?:professor|prof|dr) " + re.escape(name) + r"\b", text):
                continue
            match = re.search(r"\b" + re.escape(name) + r"\b", text)
            if match:
                mentions.append((match.start(), -len(name), matches[0]))
    result, seen = [], set()
    for _, _, record in sorted(mentions, key=lambda item: item[:2]):
        if record.id not in seen:
            result.append(record)
            seen.add(record.id)
    return result


def excluded_faculty(query: str, records: list[OpportunityRecord]) -> list[OpportunityRecord]:
    match = re.search(r"\b(?:excluding|exclude|except|other than|apart from|besides|not including|not)\b\s*(.*)|(?:排除|不要)\s*(.*)", query, re.I)
    return mentioned_faculty(next((part for part in match.groups() if part is not None), ""), records) if match else []


def query_without_exclusions(query: str) -> str:
    return re.split(r"\b(?:excluding|exclude|except|other than|apart from|besides|not including)\b|排除|不要", query, maxsplit=1, flags=re.I)[0].strip()


def filter_records(records: list[OpportunityRecord], filters: SearchFilters,
                   now: datetime | None = None) -> list[OpportunityRecord]:
    now = now if now is not None else get_current_time()
    matches = []
    for record in records:
        if get_lifecycle_status(record, now) == "expired":
            continue
        if filters.record_types and record.record_type not in filters.record_types:
            continue
        if filters.departments and not any(
            canonical_department(value) == canonical_department(record.department or "") for value in filters.departments
        ):
            continue
        if filters.event_start_from is not None or filters.event_start_until is not None:
            when = record.event_start
            if record.record_type not in {"academic_event", "career_event"} or when is None:
                continue
            if filters.event_start_from is not None and when < filters.event_start_from:
                continue
            if filters.event_start_until is not None and when >= filters.event_start_until:
                continue
        if filters.upcoming_only and record.record_type in {"academic_event", "career_event"}:
            when = record.event_start
            if when is None or when.astimezone(timezone.utc) <= now.astimezone(timezone.utc):
                continue
        matches.append(record)
    return matches
