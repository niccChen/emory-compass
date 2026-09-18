from __future__ import annotations

import re

from app.models import SearchFilters, TurnPlan


FACULTY_MARKERS = ("faculty", "professor", "researcher", "lab", "research", "教授", "实验室", "科研")
ACADEMIC_EVENT_MARKERS = ("seminar", "colloquium", "academic event", "talk", "讲座", "学术活动")
CAREER_EVENT_MARKERS = ("career fair", "networking", "info session", "career event", "招聘会", "职业活动")
CAREER_RESOURCE_MARKERS = ("internship", "resume", "handshake", "interview", "实习", "简历", "面试")
FOLLOW_UP_MARKERS = ("those", "them", "these", "其中", "这些", "上面")
COMPARE_MARKERS = ("compare", "difference", "which is better", "比较", "区别", "哪个更")
UPCOMING_MARKERS = ("upcoming", "this week", "next week", "future", "最近", "本周", "下周")

DEPARTMENT_ALIASES = {
    "computer science": ("computer science", "cs", "计算机"),
    "biology": ("biology", "bio", "生物"),
    "psychology": ("psychology", "psych", "心理"),
}


def _contains(text: str, markers: tuple[str, ...]) -> bool:
    return any(marker in text for marker in markers)


def _departments(text: str) -> list[str]:
    found = []
    for canonical, aliases in DEPARTMENT_ALIASES.items():
        if any(re.search(rf"\b{re.escape(alias)}\b", text) for alias in aliases if alias.isascii()) or any(
            alias in text for alias in aliases if not alias.isascii()
        ):
            found.append(canonical)
    return found


def classify_turn(query: str, has_context: bool) -> TurnPlan:
    text = " ".join(query.lower().split())
    departments = _departments(text)
    upcoming_only = _contains(text, UPCOMING_MARKERS)

    if has_context and _contains(text, COMPARE_MARKERS):
        return TurnPlan(
            intent="compare_previous_results",
            action="filter_working_set",
            reason="The user is comparing records already in the current working set.",
            filters=SearchFilters(departments=departments, upcoming_only=upcoming_only),
        )

    if has_context and _contains(text, FOLLOW_UP_MARKERS):
        return TurnPlan(
            intent="filter_previous_results",
            action="filter_working_set",
            reason="The query refers to previously retrieved Compass results.",
            filters=SearchFilters(departments=departments, upcoming_only=upcoming_only),
        )

    if _contains(text, CAREER_EVENT_MARKERS):
        intent = "career_event_search"
        record_types = ["career_event"]
    elif _contains(text, ACADEMIC_EVENT_MARKERS):
        intent = "academic_event_search"
        record_types = ["academic_event"]
    elif _contains(text, CAREER_RESOURCE_MARKERS):
        intent = "career_resource_search"
        record_types = ["career_resource", "career_event"]
    elif _contains(text, FACULTY_MARKERS):
        intent = "faculty_search"
        record_types = ["faculty"]
    else:
        intent = "general_navigation"
        record_types = []

    return TurnPlan(
        intent=intent,
        action="retrieve_new",
        reason="The request starts a new source-grounded Compass search.",
        filters=SearchFilters(
            record_types=record_types,
            departments=departments,
            upcoming_only=upcoming_only,
        ),
    )

