from __future__ import annotations

from app.models import EvidenceSnippet, RankedRecord, TurnPlan


def grounded_answer(query: str, plan: TurnPlan, results: list[RankedRecord], evidence: list[EvidenceSnippet]) -> str:
    if not results:
        return (
            "I could not find a verified Compass record matching that request. "
            "Try a broader topic or use the official Emory department and Career Center links."
        )

    if plan.intent == "compare_previous_results":
        selected = results[:2]
        lines = ["Here is a source-grounded comparison of the current results:"]
        lines.extend(
            f"- {item.record.title}: {item.record.summary} [{item.record.source_name}]({item.record.source_url})"
            for item in selected
        )
        return "\n".join(lines)

    lines = [f"I found {len(results)} verified result{'s' if len(results) != 1 else ''} for your request:"]
    for item in results:
        record = item.record
        lines.append(
            f"- {record.title} — {record.summary} "
            f"[{record.source_name}]({record.source_url})"
        )
    lines.append("Open an official source to confirm the latest details before taking action.")
    return "\n".join(lines)

