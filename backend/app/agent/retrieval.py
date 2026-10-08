import re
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
        if filters.upcoming_only and record.record_type in {"academic_event", "career_event"}:
            when = record.event_start
            if when is None or when.astimezone(timezone.utc) <= now.astimezone(timezone.utc):
                continue
        matches.append(record)
    return matches
