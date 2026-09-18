import re
from datetime import datetime, timezone

from app.models import OpportunityRecord, SearchFilters


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is",
    "of", "on", "or", "the", "to", "with", "i", "me", "find", "show", "want",
    "looking", "emory", "please", "those", "these", "which", "them",
}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def filter_records(records: list[OpportunityRecord], filters: SearchFilters) -> list[OpportunityRecord]:
    now = datetime.now(timezone.utc)
    matches = []
    for record in records:
        if filters.record_types and record.record_type not in filters.record_types:
            continue
        if filters.departments and not any(
            value.lower() in (record.department or "").lower() for value in filters.departments
        ):
            continue
        if filters.upcoming_only and record.record_type in {"academic_event", "career_event"}:
            when = record.event_start
            if when is None or (when if when.tzinfo else when.replace(tzinfo=timezone.utc)) < now:
                continue
        matches.append(record)
    return matches
