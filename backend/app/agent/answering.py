from app.agent.evidence import navigation_field, simple_catalog_request
from app.models import EvidenceSnippet, RankedRecord, TurnPlan


def citation(snippet: EvidenceSnippet) -> str:
    return f"[{snippet.citation}]({snippet.source_url})"


def lab_links(results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    lines = ["Lab links recorded in the catalog (not live-checked in this response):"]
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
        lines.append(f"- {index}. {result.record.title}: {snippet.source_excerpt} {citation(snippet)}")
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
    contrasts = []
    for index, (result, snippet) in enumerate(profiles):
        others = set().union(*(tags for i, tags in enumerate(tag_sets) if i != index))
        distinct = sorted(tag_sets[index] - others)
        if distinct:
            contrasts.append(f"{result.record.title}'s catalog lists {'; '.join(distinct[:4])} {citation(snippet)}")
    if contrasts:
        lines.append("Difference in the supplied descriptions: " + "; whereas ".join(contrasts) + ". These are catalog-label differences, not claims of exclusive expertise.")
    lines.append("The evidence does not establish which person is recruiting or is a better fit for an unstated goal.")
    return "\n\n".join(lines)


def grounded_answer(query: str, plan: TurnPlan, results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    if not results:
        if plan.action != "retrieve_new":
            return ("No matching catalog records were retrieved. I couldn’t find a direct match within these results for that request. "
                    "Your previous results are still available. You can try another condition or search a broader topic.")
        return ("No matching catalog records were retrieved. I couldn’t find a direct match in the current catalog. "
                "Compass covers a curated selection of Emory resources, so this doesn’t mean the research or opportunity doesn’t exist. "
                "Try a broader topic below, or explore the catalog.")
    if plan.intent == "compare_previous_results":
        return compare_evidence(results, evidence)
    field = navigation_field(query)
    if field == "lab_url" and simple_catalog_request(query, [r.record.title for r in results], links=True):
        return lab_links(results, evidence)
    intro = {
        "aspect_filter": "Previous candidates ranked for the requested aspect; these are not all confirmed matches:",
        "follow_up_on_previous_results": "Evidence from your previous results:",
        "combination_exploration": "Evidence for the combined request:",
    }.get(plan.intent, "Ranked catalog candidates, not confirmed matches to every requested condition:")
    lines = [intro]
    for result in results:
        snippet = next((s for s in evidence if s.record_id == result.record.id), None)
        if snippet and snippet.source == "catalog_profile":
            # Present structured evidence as readable results, without exposing
            # internal field names or a mechanically cut-off summary.
            department = result.record.department or result.record.organization or "Department not listed"
            description = snippet.source_excerpt.split("\nCatalog summary: ", 1)[-1]
            if description and description[-1] not in ".!?":
                description = description.rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
            lines.append(f"- **{result.record.title}** ({department}): {description} {citation(snippet)}")
        elif snippet:
            lines.append(f'- {snippet.title} (catalog {snippet.source}): {snippet.source_excerpt} {citation(snippet)}')
        else:
            lines.append(f"- {result.record.title}: omitted from the bounded evidence context; no supported description is available here.")
    lines.append("Catalog descriptions may be summaries, not necessarily verbatim quotations. Check the linked sources for current details; student openings, funding and eligibility are not confirmed here.")
    return "\n\n".join(lines)
