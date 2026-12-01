# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Explicit next searches after abstention, without relaxing the relevance gate."""
import re
from datetime import datetime

from app.agent.retrieval import filter_records
from app.models import OpportunityRecord, SearchFilters, SuggestedSearch, TurnPlan


# These are suggested changes of scope, never evidence that a professor works
# on the original topic. Offer a topic only if it appears in eligible records.
BROADER_TOPICS = [
    (r"\bcell walls?\b", ["cell biology", "molecular biology", "plant biology"]),
    (r"\b(?:cells?|cellular)\b", ["cell biology", "molecular biology"]),
    (r"\b(?:nlp|natural language processing|language models?)\b", ["machine learning", "artificial intelligence"]),
    (r"\b(?:machine learning|deep learning)\b", ["artificial intelligence", "data science"]),
    (r"\b(?:neuro|brain|neuroscience)\b", ["neuroscience", "behavior"]),
]


def suggested_searches(query: str, plan: TurnPlan, records: list[OpportunityRecord],
                       now: datetime) -> list[SuggestedSearch]:
    eligible = filter_records(records, plan.filters, now)
    suggestions = []
    departments = " and ".join(plan.filters.departments)
    faculty = [r for r in eligible if r.record_type == "faculty"]
    for pattern, topics in BROADER_TOPICS:
        if not re.search(pattern, query, flags=re.I):
            continue
        for topic in topics:
            if topic.casefold() in query.casefold():
                continue
            if not any(re.search(r"\b" + re.escape(topic) + r"\b", r.searchable_text, flags=re.I) for r in faculty):
                continue
            suggestions.append(SuggestedSearch(label=f"Explore {topic}",
                query=f"Find {departments + ' ' if departments else ''}professors researching {topic}",
                explanation="Try this broader research direction. These results may not cover your original topic."))
        if suggestions:
            break
    if faculty:
        suggestions.append(SuggestedSearch(label=f"Browse {departments.title() + ' ' if departments else ''}faculty",
            query=f"Find {departments + ' ' if departments else ''}research faculty",
            explanation="Remove the topic condition and browse faculty in the current scope."))
    else:
        resources = filter_records(records, SearchFilters(record_types=["career_resource"]), now)
        if resources:
            suggestions.append(SuggestedSearch(label="Explore career resources",
                query="Find internship and career resources through Emory",
                explanation="Explore ongoing resources as a different starting point."))
    return suggestions[:3]
