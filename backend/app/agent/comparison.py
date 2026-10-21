"""Deterministic, source-linked comparisons of catalog fields."""

from app.models import ComparisonRow, ComparisonValue, EvidenceSnippet, RankedRecord, RecordComparison


def build_comparison(results: list[RankedRecord]) -> RecordComparison:
    records = [result.record for result in results]
    fields = [
        ("Department", lambda r: r.department or "Not listed"),
        ("Research / opportunity focus", lambda r: r.summary),
        ("Listed topics", lambda r: "; ".join(r.tags) or "Not listed"),
        ("Audience", lambda r: "; ".join(r.audience) or "Not listed"),
        ("Location", lambda r: r.location or "Not listed"),
        ("Source last checked", lambda r: r.last_verified_at.isoformat()),
    ]
    if any(r.record_type in {"academic_event", "career_event"} for r in records):
        fields.insert(4, ("Event starts", lambda r: r.event_start.isoformat() if r.event_start else "Not listed"))
    rows = [ComparisonRow(label=label, values=[
        ComparisonValue(record_id=r.id, text=extract(r), source_url=r.source_url) for r in records
    ]) for label, extract in fields]
    topics = [{" ".join(t.casefold().split()): t for t in r.tags} for r in records]
    shared = set.intersection(*(set(t) for t in topics)) if topics else set()
    shared_topics = [topics[0][key] for key in sorted(shared)]
    differences = []
    departments = {r.department for r in records if r.department}
    if len(departments) > 1:
        differences.append("Departments: " + "; ".join(f"{r.title} — {r.department or 'not listed'}" for r in records) + ".")
    for i, record in enumerate(records):
        other_topics = set().union(*(set(t) for j, t in enumerate(topics) if j != i))
        unique = [value for key, value in topics[i].items() if key not in other_topics]
        if unique:
            differences.append(f"{record.title} lists {', '.join(unique[:6])}; these topics are not listed for the other selections.")
    return RecordComparison(record_ids=[r.id for r in records], rows=rows,
                            shared_topics=shared_topics, differences=differences)


def comparison_answer(comparison: RecordComparison, results, evidence) -> str:
    lines = ["Side-by-side comparison of your selected records:"]
    for result in results:
        record = result.record
        snippet = next((s for s in evidence if s.record_id == record.id), None)
        if snippet:
            lines.append(f"- {record.title}: {snippet.source_excerpt} [{snippet.citation}]({snippet.source_url})")
    lines.append("The comparison table shows each profile's listed focus, departments, topics, and sources. Shared and differing topic labels describe the catalog; they do not establish the extent of research overlap.")
    lines.append("Topics missing from a profile are unknown, not ruled out. These records do not establish recruiting availability or eligibility.")
    return "\n\n".join(lines)


def comparison_evidence(results: list[RankedRecord]) -> list[EvidenceSnippet]:
    """Give every selected profile bounded, identifiable summary + field evidence.

    Comparison questions carry few topical terms, so query-based BM25 alone can
    choose a title or unrelated passage instead of the fields being compared.
    """
    snippets = []
    for result in results:
        record = result.record
        metadata = f"Department: {record.department or 'Not listed'}. Listed topics: {'; '.join(record.tags) or 'Not listed'}. Audience: {'; '.join(record.audience) or 'Not listed'}."
        for source, text in (("summary", record.summary), ("catalog_metadata", metadata)):
            snippets.append(EvidenceSnippet(
                record_id=record.id, title=record.title, source_name=record.source_name,
                source_url=record.source_url, source_excerpt=text[:800], source=source,
                matched_fields=[source], relevance_score=result.score,
                last_verified_at=record.last_verified_at,
            ))
    return snippets
