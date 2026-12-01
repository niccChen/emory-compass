# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Ground explicit event month requests independently of model planning."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from app.models import TurnPlan

EASTERN = ZoneInfo("America/New_York")
MONTHS = {name: index for index, name in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"), 1)}
EVENT_WORDS = re.compile(r"\b(?:events?|seminars?|talks?|workshops?|sessions?|colloqui(?:um|a)|career fairs?)\b|活动|讲座|研讨会", re.I)


def ground_event_month(query: str, plan: TurnPlan, now: datetime) -> TurnPlan:
    # Never retain arbitrary dates invented by a model. Month filters are owned
    # by the user's original text, not the rewritten retrieval query.
    updates = {"event_start_from": None, "event_start_until": None}
    text = query.casefold()
    faculty_only = (plan.filters.record_types == ["faculty"]
                    and bool(re.search(r"\b(?:faculty|professors?|researchers?)\b|教授|老师", text)))
    if faculty_only or not EVENT_WORDS.search(text):
        return plan.model_copy(update={"filters": plan.filters.model_copy(update=updates)})
    today = now.replace(tzinfo=EASTERN) if now.tzinfo is None else now.astimezone(EASTERN)
    year, month = today.year, today.month
    relative = re.search(r"\b(this|next) month\b|本月|这个月|下个月|下月", text)
    # Skip modal "May I/we/you..." while still finding a later named month.
    named = next((match for match in re.finditer(
        r"\b(" + "|".join(MONTHS) + r")(?:\s*,?\s*(\d{4}))?\b", text)
        if not (match.group(1) == "may" and not match.group(2)
                and re.match(r"\s+(?:i|we|you|they|he|she|it)\b", text[match.end():]))), None)
    chinese = re.search(r"(?:(\d{4})年)?(1[0-2]|[1-9])月", text)
    if relative:
        if relative.group(1) == "next" or relative.group(0) in {"下个月", "下月"}:
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    elif named:
        month = MONTHS[named.group(1)]
        preceding_year = re.search(r"(\d{4})\s*$", text[:named.start()])
        if named.group(2) or preceding_year:
            year = int(named.group(2) or preceding_year.group(1))
        elif re.search(r"\bnext\s*$", text[:named.start()]) and month <= today.month:
            year += 1
    elif chinese:
        month = int(chinese.group(2))
        if chinese.group(1):
            year = int(chinese.group(1))
    else:
        return plan.model_copy(update={"filters": plan.filters.model_copy(update=updates)})
    if not 1 <= year <= 9998:
        return plan.model_copy(update={"filters": plan.filters.model_copy(update=updates)})
    start = datetime(year, month, 1, tzinfo=EASTERN)
    end = datetime(year + (month == 12), month % 12 + 1, 1, tzinfo=EASTERN)
    updates.update(event_start_from=start, event_start_until=end)
    # A date-scoped event request cannot be satisfied by non-event records.
    types = [kind for kind in plan.filters.record_types if kind in {"academic_event", "career_event"}]
    updates["record_types"] = types or ["academic_event", "career_event"]
    return plan.model_copy(update={"filters": plan.filters.model_copy(update=updates)})
