from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime, timezone

from app.models import OpportunityRecord, RankedRecord, SearchFilters


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
STOPWORDS = {
    "a", "an", "and", "are", "at", "for", "from", "i", "in", "is", "me", "of", "on",
    "or", "the", "to", "with", "find", "show", "want", "looking", "emory",
}


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text) if token.lower() not in STOPWORDS]


def _matches_department(record: OpportunityRecord, departments: list[str]) -> bool:
    if not departments:
        return True
    department = (record.department or "").lower()
    return any(item.lower() in department for item in departments)


def _is_upcoming(record: OpportunityRecord) -> bool:
    if record.record_type not in {"academic_event", "career_event"}:
        return True
    if record.event_start is None:
        return False
    now = datetime.now(timezone.utc)
    event_start = record.event_start
    if event_start.tzinfo is None:
        event_start = event_start.replace(tzinfo=timezone.utc)
    return event_start >= now


def rank_records(
    query: str,
    records: list[OpportunityRecord],
    filters: SearchFilters,
    profile_interests: list[str] | None = None,
    top_k: int = 5,
) -> list[RankedRecord]:
    candidates = [
        record
        for record in records
        if (not filters.record_types or record.record_type in filters.record_types)
        and _matches_department(record, filters.departments)
        and (not filters.upcoming_only or _is_upcoming(record))
    ]
    if not candidates:
        return []

    query_terms = set(tokenize(" ".join([query, *(profile_interests or []), *filters.topics])))
    document_terms = [set(tokenize(record.searchable_text)) for record in candidates]
    document_frequency = Counter(term for terms in document_terms for term in terms)

    ranked: list[RankedRecord] = []
    for record, terms in zip(candidates, document_terms, strict=True):
        matched = sorted(query_terms & terms)
        lexical = sum(math.log((len(candidates) + 1) / (document_frequency[term] + 1)) + 1 for term in matched)
        tag_terms = set(tokenize(" ".join(record.tags)))
        tag_bonus = len(query_terms & tag_terms) * 1.5
        department_bonus = 1.0 if filters.departments and _matches_department(record, filters.departments) else 0.0
        freshness_days = max((datetime.now().date() - record.last_verified_at).days, 0)
        freshness_bonus = max(0.0, 1.0 - freshness_days / 365.0)
        score = lexical + tag_bonus + department_bonus + 0.25 * freshness_bonus
        ranked.append(RankedRecord(record=record, score=round(score, 4), matched_terms=matched))

    ranked.sort(key=lambda item: (item.score, item.record.last_verified_at), reverse=True)
    return ranked[:top_k]

