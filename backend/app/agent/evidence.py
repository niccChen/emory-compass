from app.models import EvidenceSnippet, RankedRecord


def gather_evidence(results: list[RankedRecord]) -> list[EvidenceSnippet]:
    return [
        EvidenceSnippet(
            record_id=result.record.id,
            title=result.record.title,
            source_name=result.record.source_name,
            source_url=result.record.source_url,
            source_excerpt=result.record.source_excerpt,
            matched_fields=["tags", "summary"] if result.matched_terms else ["record_type"],
            relevance_score=result.score,
            last_verified_at=result.record.last_verified_at,
        )
        for result in results
    ]

