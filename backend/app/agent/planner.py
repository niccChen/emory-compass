# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import re

from app.models import RankedRecord, SearchFilters, TurnPlan


FOLLOW_UP_MARKERS = ("which of those", "which of them", "among those", "among them", "which one",
                     "what about", "does it", "do they", "that one", "those", "these", "其中", "这些")
COMPARE_MARKERS = ("compare", "top two", "difference", "stronger match", "strongest match",
                   "which is better", "比较", "区别")
ASPECT_MARKERS = ("also includes", "also include", "also has", "mentions", "handles", "focuses on",
                  "covers", "only", "只看", "只要")
SIMILAR_MARKERS = ("similar opportunities", "similar to ", "related to this",
                   "similar professor", "similar faculty", "find similar", "more like", "类似")
COMBINATION_MARKERS = ("combine", "combination", "plus", "together with", "if i add", "结合")
DEPARTMENTS = {
    "computer science": ("computer science", "cs", "计算机科学", "计算机"),
    "data and decision sciences": ("data and decision sciences", "data & decision sciences", "dds", "数据与决策科学"),
    "neuroscience and behavioral biology": ("neuroscience and behavioral biology", "neuroscience & behavioral biology", "nbb", "神经科学与行为生物学"),
    "biology": ("biology", "bio", "生物学", "生物"),
    "chemistry": ("chemistry", "chem", "化学"),
    "psychology": ("psychology", "psych", "心理学", "心理"),
}


def canonical_department(value: str) -> str:
    value = " ".join(value.casefold().split())
    return next((name for name, aliases in DEPARTMENTS.items() if value in aliases), value)


def department_mentions(query: str) -> list[str]:
    text = " ".join(query.casefold().split())
    matches = []
    for name, aliases in DEPARTMENTS.items():
        for alias in aliases:
            pattern = rf"\b{re.escape(alias)}\b" if alias.isascii() else re.escape(alias)
            matches.extend((m.start(), m.end(), name) for m in re.finditer(pattern, text))
    # The Biology inside the full NBB name is not a second department.
    accepted = []
    for start, end, name in sorted(matches, key=lambda m: -(m[1] - m[0])):
        if not any(start < other_end and end > other_start for other_start, other_end, _ in accepted):
            accepted.append((start, end, name))
    return list(dict.fromkeys(name for _, _, name in sorted(accepted)))


def explicit_departments(query: str) -> list[str]:
    """Department restrictions need user wording that identifies a search scope.

    A research topic (cell biology) or the student's major is not a request to
    exclude professors in other departments.
    """
    text = " ".join(query.casefold().split())
    mentioned = department_mentions(query)
    if not mentioned:
        return []
    aliases = sorted({alias for name in mentioned for alias in DEPARTMENTS[name]}, key=len, reverse=True)
    alias_pattern = "(?:" + "|".join(re.escape(alias) for alias in aliases) + ")"
    remainder = text
    for alias in aliases:
        pattern = rf"\b{re.escape(alias)}\b" if alias.isascii() else re.escape(alias)
        remainder = re.sub(pattern, " ", remainder)
    browse_words = {"find", "show", "list", "browse", "me", "all", "the", "emory", "in", "from", "within",
                    "and", "or", "research", "faculty", "professor", "professors", "researcher", "researchers",
                    "department", "departments", "dept"}
    pure_browse = not (set(re.findall(r"[^\W_]+", remainder)) - browse_words)
    result = []
    topic_prefix = r"\b(?:cell|molecular|computational|evolutionary|developmental|synthetic|systems|organic|inorganic|physical|analytical|medicinal|cognitive|social)\s+$"
    conjunction = r"\s*(?:and|or|,|&|和|与|、)\s*"
    for name in mentioned:
        for alias in sorted(DEPARTMENTS[name], key=len, reverse=True):
            pattern = rf"\b{re.escape(alias)}\b" if alias.isascii() else re.escape(alias)
            for match in re.finditer(pattern, text):
                before, after = text[:match.start()], text[match.end():]
                department_label = bool(re.search(r"\b(?:department|dept)\s+(?:of\s+)?$", before)
                                        or re.match(r"\s*(?:departments?\b|dept\b|系|学院)", after))
                staff_after = bool(re.match(rf"(?:{conjunction}{alias_pattern})*\s+(?:research\s+)?(?:faculty|professors?|researchers?)\b", after))
                staff_before = bool(re.search(rf"\b(?:who|faculty|professors?|researchers?)\s+(?:in|from|within)\s+(?:the\s+)?(?:{alias_pattern}{conjunction})*$", before))
                if department_label or (not re.search(topic_prefix, before) and (pure_browse or staff_after or staff_before)):
                    result.append(name)
                    break
            if name in result:
                break
    return result


EVENT_TYPES = ("academic_event", "career_event")
CAREER_EVENT_WORDS = re.compile(r"\bcareer\b|\bcpd\b|\bcareer\s+fairs?\b|\bnetworking\b|职业", re.I)
ACADEMIC_EVENT_WORDS = re.compile(r"\bacademic\b|\bseminars?\b|\bcolloqui(?:um|a)\b|学术|讲座", re.I)


def widen_event_types(query: str, record_types: list[str]) -> list[str]:
    """Search both event types unless the student names one.

    Students do not know whether an event is stored as an academic or a career
    event (a master's info session is a career event), so a planner choosing
    one type on its own must not hide the other.
    """
    if not set(record_types) & set(EVENT_TYPES):
        return record_types
    career, academic = bool(CAREER_EVENT_WORDS.search(query)), bool(ACADEMIC_EVENT_WORDS.search(query))
    if career != academic:
        keep = "career_event" if career else "academic_event"
        return [t for t in record_types if t not in EVENT_TYPES or t == keep] + ([keep] if keep not in record_types else [])
    return list(record_types) + [t for t in EVENT_TYPES if t not in record_types]


def ground_department_filters(query: str, plan: TurnPlan) -> TurnPlan:
    """Enforce scope after planning, including when an LLM ignores its prompt."""
    departments = explicit_departments(query)
    text = plan.query_text
    mentioned = set(department_mentions(query))
    for inferred in plan.filters.departments:
        name = canonical_department(inferred)
        if name in mentioned:
            continue  # Preserve actual topic wording, such as "cell biology".
        for alias in sorted(DEPARTMENTS.get(name, (inferred,)), key=len, reverse=True):
            pattern = rf"\b{re.escape(alias)}\b" if alias.isascii() else re.escape(alias)
            text = re.sub(pattern, " ", text, flags=re.I)
    text = re.sub(r"\b(?:and|or)\s+(?=(?:faculty|professors?|researchers?)\b)", "", text, flags=re.I)
    record_types = plan.filters.record_types
    if (re.search(r"\bworkshops?\b|工作坊", query, re.I)
            and not re.search(r"\b(?:faculty|professors?|mentors?|researchers?)\b|教授|老师", query, re.I)):
        # A workshop is an event, but the model must not arbitrarily exclude
        # career workshops by inventing an academic-only type constraint.
        if re.search(r"\b(?:career|cpd|resume|résumé|internship)\b|职业|简历", query, re.I):
            record_types = ['career_event']
        elif re.search(r"\bacademic\b|学术", query, re.I):
            record_types = ['academic_event']
        else:
            record_types = ['academic_event','career_event']
    else:
        record_types = widen_event_types(query, record_types)
    return plan.model_copy(update={"filters": plan.filters.model_copy(update={"departments": departments,"record_types":record_types}),
                                   "query_text": " ".join(text.split())})


def is_referential_navigation(query: str) -> bool:
    """A request for links to prior people, rather than a new faculty search."""
    text = query.casefold()
    reference = re.search(r"\b(?:their|them|these|those|his|her|its|that\s+(?:professor|person|researcher)|this\s+(?:professor|person|researcher)|first|second|third|fourth|fifth|top\s+(?:two|three|\d+))\b", text)
    online_lab = re.search(r"\b(?:labs?|laboratory|laboratories)\b.*\bonline\b", text)
    if not reference or not (re.search(r"\b(?:websites?|webpages?|homepages?|urls?|links?|profiles?|pages?)\b", text) or online_lab):
        return False
    # In "Find ML professors and their lab websites", "their" refers to the
    # newly requested professors, not necessarily the previous result set.
    prefix = text[:reference.start()]
    if re.search(r"\b(?:find|show|list|recommend|search|give|get)\b", prefix):
        allowed = {"find", "show", "list", "recommend", "search", "give", "get", "me", "the", "a", "for", "of", "and",
                   "lab", "labs", "laboratory", "laboratories", "online", "where", "can", "could", "i", "each", "websites", "website", "links", "link", "urls", "url",
                   "official", "profiles", "profile", "pages", "page", "previous", "selected", "results"}
        if set(re.findall(r"[a-z]+", prefix)) - allowed:
            return False
    return True


def is_referential_fact_request(query: str) -> bool:
    """Ask about known subjects' facts; missing metadata must not erase them.

    Explicit new searches and filters still apply their own relevance rules.
    """
    text = query.casefold()
    if re.search(r"\b(?:only|filter|exclude|instead|switch|compare|difference)\b", text):
        return False
    if re.match(r"\s*(?:find|search|recommend|show|list)\b", text):
        return False
    reference = re.search(r"\b(?:their|them|those|these|the\s+two|that\s+(?:professor|researcher|talk|seminar|event)|this\s+(?:professor|talk|seminar|event))\b", text)
    fact = re.search(r"\b(?:funding|funded|paid|positions?|openings?|recruiting|accepting|guarantees?|promises?|eligible|eligibility|attend|registering|registration|deadlines?|websites?|urls?)\b", text)
    return bool(reference and fact)


SINGLE_SUBJECT = re.compile(
    r"\b(?:it|its|that one|this one|(?:that|this|the) (?:event|session|info session|workshop|talk|seminar|program|lab|professor|resource|listing))\b")
PLURAL_OR_NEW = re.compile(r"\b(?:they|them|their|those|these|both|each|all|any|other|others|compare|first|second|third|last two)\b")


def refers_to_single_subject(query: str) -> bool:
    """A follow-up about one thing ("Do I need to sign up for it?"), not a new search or a group."""
    text = query.casefold()
    if re.match(r"\s*(?:find|search|show|list|recommend)\b", text) or PLURAL_OR_NEW.search(text):
        return False
    return bool(SINGLE_SUBJECT.search(text))


def extract_filters(query: str) -> SearchFilters:
    text = query.lower()
    departments = explicit_departments(query)
    types = []
    registration_help = ("handshake" in text
                         and any(m in text for m in ("how do", "how can", "how to", "where do", "where can"))
                         and any(m in text for m in ("register", "rsvp", "sign up")))
    if registration_help:
        types = ["career_resource"]
    elif any(m in text for m in ("career event", "career fair", "networking", "info session", "职业活动")):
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
    navigation = is_referential_navigation(query)
    choices = [
        (tuple(marker for marker in COMPARE_MARKERS if marker != "top two" or not navigation), "compare_previous_results", "rerank_existing", "Compare the current working set."),
        (SIMILAR_MARKERS, "similar_opportunity_search", "retrieve_new", "Search beyond the working set using its lead result."),
        (COMBINATION_MARKERS, "combination_exploration", "retrieve_new", "Search a combined request with previous results as context."),
        (ASPECT_MARKERS, "aspect_filter", "rerank_existing", "Filter the working set by the requested aspect."),
        (FOLLOW_UP_MARKERS, "follow_up_on_previous_results", "rerank_existing", "The question refers to earlier results."),
    ]
    if has_context:
        if (navigation and not any(marker in text for marker in COMPARE_MARKERS)) or is_referential_fact_request(query):
            return TurnPlan(intent="follow_up_on_previous_results", action="rerank_existing",
                            reason="Answer a fact or link question about the referenced subjects.",
                            query_text=query, filters=SearchFilters())
        for markers, intent, action, reason in choices:
            if any(marker in text for marker in markers):
                return TurnPlan(intent=intent, action=action, reason=reason,
                                query_text=query, filters=extract_filters(query))
        if navigation:
            return TurnPlan(intent="follow_up_on_previous_results", action="rerank_existing",
                            reason="Return links for the referenced previous results.", query_text=query,
                            filters=extract_filters(query))
    return TurnPlan(intent="new_search", action="retrieve_new", reason="Start a new catalog search.",
                    query_text=query, filters=extract_filters(query))


def enrich_query_with_context(query: str, plan: TurnPlan, ranked: list[RankedRecord], last_query: str = "") -> str:
    if not ranked:
        return query
    if plan.intent == "combination_exploration":
        context = f"\nOriginal search: {last_query}" if last_query else ""
        return query + context + "\n\nPrior results for context: " + "; ".join(r.record.title for r in ranked[:2])
    if plan.intent == "similar_opportunity_search":
        lead = ranked[0].record
        return f"{query}\n\nReference: {lead.title}. {lead.summary} Topics: {'; '.join(lead.tags)}"
    if plan.action != "retrieve_new" and last_query:
        return f"{query}\n\nOriginal search: {last_query}"
    return query


def has_positional_reference(query: str) -> bool:
    query = re.sub(r"\b(?:first|second|third|fourth|fifth)[-\s]+year\b", "student", query, flags=re.I)
    return bool(re.search(r"\b(?:first|second|third|fourth|fifth|top\s+(?:\d+|one|two|three|four|five))\b", query, re.I))


def resolve_references(query: str, ranked: list[RankedRecord]) -> list[RankedRecord]:
    """Resolve explicit positions in the displayed prior order, never by relevance."""
    text = query.casefold()
    text = re.sub(r"\b(?:first|second|third|fourth|fifth)[-\s]+year\b", "student", text)
    counts = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    match = re.search(r"\b(?:first|top)\s+(\d+|one|two|three|four|five)\b", text)
    if match:
        value = match.group(1)
        count = int(value) if value.isdigit() else counts[value]
        return ranked[:count]
    ordinals = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4}
    positions = [ordinals[word] for word in re.findall(r"\b(first|second|third|fourth|fifth)\b", text)]
    if positions:
        return [ranked[i] for i in sorted(set(positions)) if i < len(ranked)]
    if is_referential_fact_request(query) and re.search(r"\b(?:that|this)\s+(?:professor|researcher|talk|seminar|event)\b", text):
        return ranked[:1]
    return ranked


def search_query_for_plan(query: str, plan: TurnPlan) -> str:
    """Separate faculty-search instructions from the topic used for ranking.

    This rewrites the query only; it never scores or removes candidates.
    Keep the original request when it is pure browsing with no remaining topic.
    """
    faculty_query = plan.filters.record_types == ["faculty"] or (
        not plan.filters.record_types and bool(plan.filters.departments))
    if not faculty_query and plan.intent != "aspect_filter":
        return query
    text = query
    for department in plan.filters.departments:
        aliases = DEPARTMENTS.get(canonical_department(department), (department,))
        for alias in sorted(aliases, key=len, reverse=True):
            pattern = rf"\b{re.escape(alias)}\b" if alias.isascii() else re.escape(alias)
            text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    prefix = re.compile(r"^\s*(?:find|show|list|who|which|only|me|those|these|of|the|in|"
                        r"faculty|professors?|researchers?|researching|studying|studies|study|"
                        r"working|works|focused|focuses|focusing|on)\b\s*", re.IGNORECASE)
    while True:
        rewritten = prefix.sub("", text)
        if rewritten == text:
            break
        text = rewritten
    text = text.strip(" .?!")
    return text or query
