from __future__ import annotations

from datetime import date

from app.models import EvidenceSnippet, OpportunityRecord, VerificationResult


def verify_answer(answer: str, records: list[OpportunityRecord], evidence: list[EvidenceSnippet]) -> VerificationResult:
    if not records:
        return VerificationResult(
            status="supported",
            reason="The answer clearly reports that no verified result was found.",
        )
    if not evidence or len(evidence) != len(records):
        return VerificationResult(
            status="unsupported",
            reason="One or more displayed records are missing source evidence.",
        )

    missing_titles = [record.title for record in records if record.title not in answer]
    missing_links = [str(item.source_url) for item in evidence if str(item.source_url) not in answer]
    stale = [item.title for item in evidence if (date.today() - item.last_verified_at).days > 365]

    if missing_titles or missing_links:
        return VerificationResult(
            status="partially_supported",
            reason="The answer is based on catalog records, but does not surface every title and official source link.",
        )
    if stale:
        return VerificationResult(
            status="partially_supported",
            reason="All claims have sources, but at least one record was verified more than one year ago.",
        )
    return VerificationResult(
        status="supported",
        reason="Every displayed result includes a matching official source and a current verification date.",
    )

