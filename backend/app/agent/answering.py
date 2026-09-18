from app.models import EvidenceSnippet, RankedRecord, TurnPlan


def grounded_answer(query: str, plan: TurnPlan, results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    if not results:
        return "No matching catalog records were retrieved. Try a broader request or check the official sources."
    intro = {
        "compare_previous_results": "Comparison of the retrieved evidence:",
        "aspect_filter": "Evidence for the requested aspect:",
        "follow_up_on_previous_results": "Evidence from your previous results:",
        "combination_exploration": "Evidence for the combined request:",
    }.get(plan.intent, "Retrieved source excerpts:")
    lines = [intro]
    for result in results:
        snippet = next((s for s in evidence if s.record_id == result.record.id), None)
        if snippet:
            lines.append(f'- {snippet.title}: "{snippet.source_excerpt}" [{snippet.citation}]({snippet.source_url})')
    lines.append("These excerpts do not establish unmentioned eligibility or recruiting availability. Confirm current details at the source.")
    return "\n\n".join(lines)
