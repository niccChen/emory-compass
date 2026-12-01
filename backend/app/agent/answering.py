# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import re

from app.agent.evidence import navigation_field, simple_catalog_request, wants_chinese_prose
from app.models import EvidenceSnippet, RankedRecord, TurnPlan


def citation(snippet: EvidenceSnippet) -> str:
    return f"[{snippet.citation}]({snippet.source_url})"


def lab_links(results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    lines = ["Listed lab websites (not live-checked):"]
    for result in results:
        link = next((s for s in evidence if s.record_id == result.record.id and s.source == "lab_url"), None)
        if link and link.link_url:
            lines.append(f"- {result.record.title}: {link.link_url} . Source: {citation(link)}")
        else:
            lines.append(f"- {result.record.title}: no lab website URL is available in the supplied catalog evidence. This does not mean no lab exists.")
    return "\n\n".join(lines)


def compare_evidence(results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    profiles = [(result, next((s for s in evidence if s.record_id == result.record.id
                             and s.source == "comparison_profile"), None)) for result in results]
    profiles = [(result, snippet) for result, snippet in profiles if snippet]
    if len(profiles) < 2:
        return "I do not have two referenced profiles with evidence to compare. Please select two results."
    lines = ["Comparison of the selected previous results, in their original order. This compares catalog descriptions, not confirmed openings:"]
    for index, (result, snippet) in enumerate(profiles, 1):
        description = snippet.source_excerpt.split("\nCatalog research tags:", 1)[0].removeprefix("Catalog summary: ")
        description = description.replace("Research profile; availability of student positions is not confirmed.", "").strip()
        lines.append(f"- {index}. {result.record.title}: {description} {citation(snippet)}")
    # Only contrast exact catalog tags present in the bounded evidence, not
    # assumed specialties or unsupported claims that one person is 'better'.
    tag_sets = [{tag.casefold() for tag in result.record.tags if tag in snippet.source_excerpt}
                for result, snippet in profiles]
    shared = set.intersection(*tag_sets)
    if shared:
        lines.append("Shared catalog research tags: " + "; ".join(sorted(shared)) + ". "
                     + " ".join(citation(s) for _, s in profiles))
    else:
        lines.append("The supplied descriptions have no identical research tags; that does not mean their research has no overlap.")
        if all(re.search(r"\b(?:neural|neuronal|neurons?|neuroscience|neuroethology)\b", snippet.source_excerpt, re.I)
               for _, snippet in profiles):
            lines.append("A shared connection in the catalog descriptions is neural or neuronal research. "
                         "This is a connection between listed topics, not evidence of collaboration or equivalent expertise. "
                         + " ".join(citation(snippet) for _, snippet in profiles))
    contrasts = []
    for index, (result, snippet) in enumerate(profiles):
        others = set().union(*(tags for i, tags in enumerate(tag_sets) if i != index))
        distinct = sorted(tag_sets[index] - others)
        if distinct:
            contrasts.append(f"{result.record.title}'s catalog lists {'; '.join(distinct[:4])} {citation(snippet)}")
    if contrasts:
        lines.append("Difference in the supplied descriptions: " + "; whereas ".join(contrasts) + ". These are catalog-label differences, not claims of exclusive expertise.")
    lines.append("Recruiting and fit beyond the stated goal remain unconfirmed.")
    return "\n\n".join(lines)


def grounded_answer(query: str, plan: TurnPlan, results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    if wants_chinese_prose(query) and plan.intent != "compare_previous_results":
        if not results:
            return "当前目录中没有找到直接匹配的记录。这不代表相关研究不存在；可以尝试更宽泛的研究方向。"
        lines = ["以下是当前目录中的相关候选人或资源；这些记录不保证满足每一项条件："]
        for result in results:
            snippet = next((s for s in evidence if s.record_id == result.record.id), None)
            if snippet:
                topics = "; ".join(result.record.tags)
                lines.append(f"- **{result.record.title}**：目录列出的方向或主题包括 {topics}。{citation(snippet)}")
        lines.append("目录未确认的招生、经费或参与资格仍属未知，请向原始来源核实。")
        return "\n\n".join(lines)
    if not results:
        if plan.action != "retrieve_new":
            return ("No matching catalog records were retrieved within these results. "
                    "Your previous results are still available; try another condition or a broader topic.")
        return ("No matching catalog records were retrieved: no direct match in the current catalog. This doesn’t mean the opportunity does not exist. "
                "Try a broader topic or explore the catalog.")
    if plan.intent == "compare_previous_results":
        return compare_evidence(results, evidence)
    field = navigation_field(query)
    if field == "lab_url" and simple_catalog_request(query, [r.record.title for r in results], links=True):
        return lab_links(results, evidence)
    intro = {
        "aspect_filter": "Previous candidates ranked for the requested aspect; these are not all confirmed matches:",
        "follow_up_on_previous_results": "Evidence from your previous results:",
        "combination_exploration": "Evidence for the combined request:",
    }.get(plan.intent, "Catalog candidates; some requested conditions may be unconfirmed:")
    lines = [intro]
    for result in results:
        snippet = next((s for s in evidence if s.record_id == result.record.id), None)
        if snippet and snippet.source == "catalog_profile":
            # Present structured evidence as readable results, without exposing
            # internal field names or a mechanically cut-off summary.
            department = result.record.department or result.record.organization or "Department not listed"
            description = snippet.source_excerpt.split("\nCatalog summary: ", 1)[-1]
            if result.record.record_type in {"academic_event", "career_event"}:
                # Keep the bounded structured time/location/audience fields when
                # a rejected AI draft falls back to the catalog.
                description = snippet.source_excerpt.replace("\nCatalog summary: ", " ")
            description = description.replace("Research profile; availability of student positions is not confirmed.", "").strip()
            if description and description[-1] not in ".!?":
                description = description.rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
            lines.append(f"- **{result.record.title}** ({department}): {description} {citation(snippet)}")
        elif snippet:
            lines.append(f'- {snippet.title} (catalog {snippet.source}): {snippet.source_excerpt} {citation(snippet)}')
        else:
            lines.append(f"- {result.record.title}: omitted from the bounded evidence context; no supported description is available here.")
    if re.search(r"\bsupervis(?:e|es|ing|ion)\b", query, re.I):
        lines.append("The supplied catalog descriptions do not establish whether the listed faculty can supervise the specific research project you asked about.")
    lines.append("Catalog summaries are not necessarily verbatim; openings, funding and eligibility are not confirmed here. Check the sources for current details.")
    return "\n\n".join(lines)
