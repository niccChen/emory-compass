from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


RecordType = Literal["faculty", "academic_event", "career_event", "career_resource"]
SearchIntent = Literal[
    "faculty_search",
    "academic_event_search",
    "career_event_search",
    "career_resource_search",
    "filter_previous_results",
    "compare_previous_results",
    "general_navigation",
]
SearchAction = Literal["retrieve_new", "filter_working_set", "reuse_context"]


class OpportunityRecord(BaseModel):
    id: str
    record_type: RecordType
    title: str
    organization: str
    department: str | None = None
    summary: str
    tags: list[str] = Field(default_factory=list)
    audience: list[str] = Field(default_factory=list)
    event_start: datetime | None = None
    event_end: datetime | None = None
    location: str | None = None
    source_name: str
    source_url: HttpUrl
    source_excerpt: str
    contact_url: HttpUrl | None = None
    registration_url: HttpUrl | None = None
    last_verified_at: date

    @property
    def searchable_text(self) -> str:
        return " ".join(
            part
            for part in (
                self.title,
                self.organization,
                self.department or "",
                self.summary,
                " ".join(self.tags),
                " ".join(self.audience),
                self.source_excerpt,
            )
            if part
        )


class SearchFilters(BaseModel):
    record_types: list[RecordType] = Field(default_factory=list)
    departments: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    upcoming_only: bool = False


class TurnPlan(BaseModel):
    intent: SearchIntent
    action: SearchAction
    reason: str
    filters: SearchFilters = Field(default_factory=SearchFilters)


class EvidenceSnippet(BaseModel):
    record_id: str
    title: str
    source_name: str
    source_url: HttpUrl
    source_excerpt: str
    matched_fields: list[str]
    relevance_score: float
    last_verified_at: date


class RankedRecord(BaseModel):
    record: OpportunityRecord
    score: float
    matched_terms: list[str] = Field(default_factory=list)


class VerificationResult(BaseModel):
    status: Literal["supported", "partially_supported", "unsupported"]
    reason: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    session_id: str = ""
    top_k: int = Field(default=5, ge=1, le=20)
    profile_interests: list[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    session_id: str
    plan: TurnPlan
    answer: str
    results: list[RankedRecord]
    evidence: list[EvidenceSnippet]
    verification: VerificationResult
    warnings: list[str] = Field(default_factory=list)

