# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator


RecordType = Literal["faculty", "academic_event", "career_event", "career_resource"]
LifecycleStatus = Literal["active", "stale", "expired"]
SearchIntent = Literal[
    "new_search",
    "follow_up_on_previous_results",
    "aspect_filter",
    "similar_opportunity_search",
    "combination_exploration",
    "compare_previous_results",
]
SearchAction = Literal["retrieve_new", "rerank_existing", "reuse_context"]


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
    lab_url: HttpUrl | None = None
    personal_url: HttpUrl | None = None
    profile_url: HttpUrl | None = None
    last_verified_at: date
    # Date the record joined the published catalog; drives "New for you". Null for the original catalog.
    added_on: date | None = None
    source_passages: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_event_times(self) -> "OpportunityRecord":
        if self.record_type in {"academic_event", "career_event"}:
            if self.event_end is None:
                raise ValueError("Events require event_end.")
            for when in (self.event_start, self.event_end):
                if when is not None and when.utcoffset() is None:
                    raise ValueError("Event times must include a timezone offset.")
            if (self.event_start is not None
                    and self.event_end.astimezone(timezone.utc) < self.event_start.astimezone(timezone.utc)):
                raise ValueError("event_end cannot be earlier than event_start.")
        return self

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
                " ".join(self.source_passages),
            )
            if part
        )


class CatalogRecordResponse(OpportunityRecord):
    lifecycle_status: LifecycleStatus


class SearchFilters(BaseModel):
    record_types: list[RecordType] = Field(default_factory=list)
    departments: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    upcoming_only: bool = False
    event_start_from: datetime | None = None
    event_start_until: datetime | None = None


class TurnPlan(BaseModel):
    intent: SearchIntent
    action: SearchAction
    reason: str
    query_text: str = ""
    filters: SearchFilters = Field(default_factory=SearchFilters)


class QueryRequirement(BaseModel):
    label: str
    text: str


class EvidenceMatch(BaseModel):
    requirement_label: str
    requirement_text: str
    record_id: str
    source: str
    source_url: HttpUrl
    evidence: str
    score: float
    verification: Literal["supported", "partially_supported", "unsupported"] = "unsupported"
    verification_reason: str = ""
    verification_mode: Literal["heuristic", "llm"] = "heuristic"


class EvidenceSnippet(BaseModel):
    record_id: str
    title: str
    source_name: str
    source_url: HttpUrl
    source_excerpt: str
    matched_fields: list[str]
    relevance_score: float
    last_verified_at: date
    source: str = "source_excerpt"
    segment_score: float = 0.0
    link_url: HttpUrl | None = None

    @property
    def citation(self) -> str:
        return f"{self.record_id} {self.source}"


class RankedRecord(BaseModel):
    record: OpportunityRecord
    score: float
    matched_terms: list[str] = Field(default_factory=list)
    features: dict[str, float] = Field(default_factory=dict)


class VerificationResult(BaseModel):
    status: Literal["supported", "partially_supported", "unsupported"]
    reason: str
    mode: Literal["heuristic", "llm"] = "heuristic"


class StageTrace(BaseModel):
    stage: Literal["plan", "recall", "rerank", "align", "synthesise", "verify"]
    mode: str
    detail: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    session_id: str = ""
    top_k: int = Field(default=5, ge=1, le=20)
    profile_interests: list[str] = Field(default_factory=list)
    action: Literal["auto", "new_search", "compare", "similar", "refine"] = "auto"
    selected_record_ids: list[str] = Field(default_factory=list, max_length=4)
    name_choices: dict[str, str] = Field(default_factory=dict, max_length=8)


class NameCandidate(BaseModel):
    record_id: str
    title: str
    department: str | None = None
    source_url: HttpUrl


class NameResolution(BaseModel):
    mention_id: str
    input_text: str
    status: Literal["exact", "corrected", "confirmed", "ambiguous", "not_found"]
    matched_record_id: str | None = None
    matched_name: str | None = None
    candidates: list[NameCandidate] = Field(default_factory=list)


class ComparisonValue(BaseModel):
    record_id: str
    text: str
    source_url: HttpUrl | None = None


class ComparisonRow(BaseModel):
    label: str
    values: list[ComparisonValue]


class RecordComparison(BaseModel):
    record_ids: list[str]
    rows: list[ComparisonRow]
    shared_topics: list[str] = Field(default_factory=list)
    differences: list[str] = Field(default_factory=list)


class SuggestedSearch(BaseModel):
    label: str
    query: str
    explanation: str


class SearchResponse(BaseModel):
    session_id: str
    plan: TurnPlan
    answer: str
    results: list[RankedRecord]
    evidence: list[EvidenceSnippet]
    verification: VerificationResult
    warnings: list[str] = Field(default_factory=list)
    requirements: list[QueryRequirement] = Field(default_factory=list)
    alignment: list[EvidenceMatch] = Field(default_factory=list)
    trace: list[StageTrace] = Field(default_factory=list)
    effective_query: str = ""
    comparison: RecordComparison | None = None
    name_resolutions: list[NameResolution] = Field(default_factory=list)
    needs_clarification: bool = False
    name_resolution_query: str = ""
    suggested_searches: list[SuggestedSearch] = Field(default_factory=list)


class RankedRecordResponse(RankedRecord):
    record: CatalogRecordResponse


class SearchResponseWithLifecycle(SearchResponse):
    results: list[RankedRecordResponse]
