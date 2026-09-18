import re

from app.models import RankedRecord, SearchFilters, TurnPlan


FOLLOW_UP_MARKERS = ("which of those", "which of them", "among those", "among them", "which one",
                     "what about", "does it", "do they", "that one", "those", "these", "其中", "这些")
COMPARE_MARKERS = ("compare", "top two", "difference", "stronger match", "strongest match",
                   "which is better", "比较", "区别")
ASPECT_MARKERS = ("also includes", "also include", "also has", "mentions", "handles", "focuses on",
                  "covers", "only", "只看", "只要")
SIMILAR_MARKERS = ("similar opportunities", "similar to this", "similar to that", "related to this",
                   "similar professor", "similar faculty", "类似")
COMBINATION_MARKERS = ("combine", "combination", "plus", "together with", "if i add", "结合")
DEPARTMENTS = {"computer science": ("computer science", "cs", "计算机"),
               "biology": ("biology", "bio", "生物"), "psychology": ("psychology", "psych", "心理")}


def extract_filters(query: str) -> SearchFilters:
    text = query.lower()
    departments = [name for name, aliases in DEPARTMENTS.items() if any(
        bool(re.search(rf"\b{re.escape(alias)}\b", text)) if alias.isascii() else alias in text
        for alias in aliases)]
    types = []
    if any(m in text for m in ("career event", "career fair", "networking", "info session", "职业活动")):
        types = ["career_event"]
    elif any(m in text for m in ("seminar", "colloquium", "academic event", "讲座")):
        types = ["academic_event"]
    elif any(m in text for m in ("internship", "handshake", "resume", "实习")):
        types = ["career_resource", "career_event"]
    elif any(m in text for m in ("faculty", "professor", "research", "lab", "教授")):
        types = ["faculty"]
    return SearchFilters(record_types=types, departments=departments, upcoming_only=any(
        m in text for m in ("upcoming", "this week", "next week", "future", "本周", "下周", "最近")))


def classify_turn(query: str, has_context: bool) -> TurnPlan:
    text = " ".join(query.lower().split())
    choices = [
        (COMPARE_MARKERS, "compare_previous_results", "rerank_existing", "Compare the current working set."),
        (SIMILAR_MARKERS, "similar_opportunity_search", "retrieve_new", "Search beyond the working set using its lead result."),
        (COMBINATION_MARKERS, "combination_exploration", "retrieve_new", "Search a combined request with previous results as context."),
        (ASPECT_MARKERS, "aspect_filter", "rerank_existing", "Filter the working set by the requested aspect."),
        (FOLLOW_UP_MARKERS, "follow_up_on_previous_results", "rerank_existing", "The question refers to earlier results."),
    ]
    if has_context:
        for markers, intent, action, reason in choices:
            if any(marker in text for marker in markers):
                return TurnPlan(intent=intent, action=action, reason=reason,
                                query_text=query, filters=extract_filters(query))
    return TurnPlan(intent="new_search", action="retrieve_new", reason="Start a new catalog search.",
                    query_text=query, filters=extract_filters(query))


def enrich_query_with_context(query: str, plan: TurnPlan, ranked: list[RankedRecord]) -> str:
    if not ranked:
        return query
    if plan.intent == "combination_exploration":
        return query + "\n\nPrior results for context: " + "; ".join(r.record.title for r in ranked[:2])
    if plan.intent == "similar_opportunity_search":
        lead = ranked[0].record
        return f"{query}\n\nReference: {lead.id} {lead.title}. {lead.summary}"
    return query
