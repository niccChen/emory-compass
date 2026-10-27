import re
import math
from collections import Counter
from functools import lru_cache

from rank_bm25 import BM25Okapi

from app.agent.retrieval import tokenize
from app.models import EvidenceMatch, EvidenceSnippet, OpportunityRecord, QueryRequirement, RankedRecord


def decompose_query_heuristic(query: str) -> list[QueryRequirement]:
    normalized = " ".join(query.split())
    pieces = [p.strip(" ;,.") for p in re.split(r";\s*|\band\b|\bwith\b|\bbut\b", normalized,
                                              flags=re.IGNORECASE) if p.strip(" ;,.")]
    return [QueryRequirement(label=f"R{i + 1}", text=p) for i, p in enumerate(pieces[:12])]


def candidate_segments(record: OpportunityRecord) -> list[tuple[str, str]]:
    segments = [("title", record.title), ("summary", record.summary), ("source_excerpt", record.source_excerpt)]
    segments.extend((f"passage_{i}", p) for i, p in enumerate(record.source_passages, 1))
    return [(source, text) for source, text in segments if text.strip()]


@lru_cache(maxsize=256)
def _segment_bm25(texts: tuple[str, ...]) -> BM25Okapi:
    corpus = [tokenize(text) or [""] for text in texts]
    model = BM25Okapi(corpus)
    # Short profiles have only a few segments: positive IDF prevents an unrelated
    # zero-score title outranking matching prose with a negative Robertson IDF.
    counts = Counter(term for tokens in corpus for term in set(tokens))
    model.idf = {term: math.log(1 + (len(corpus) - count + 0.5) / (count + 0.5))
                 for term, count in counts.items()}
    return model


def rank_candidate_segments(query: str, record: OpportunityRecord) -> list[tuple[str, str, float]]:
    segments = candidate_segments(record)
    if not segments:
        return []
    scores = _segment_bm25(tuple(text for _, text in segments)).get_scores(tokenize(query))
    return sorted([(source, text, float(score)) for (source, text), score in
                   zip(segments, scores, strict=True)],
                  key=lambda item: (item[2], item[0] == "source_excerpt" or item[0].startswith("passage_")),
                  reverse=True)


def build_requirement_chart(requirements: list[QueryRequirement], results: list[RankedRecord]) -> list[EvidenceMatch]:
    chart = []
    for result in results:
        for requirement in requirements:
            segments = rank_candidate_segments(requirement.text, result.record)
            if segments:
                source, text, score = segments[0]
                chart.append(EvidenceMatch(requirement_label=requirement.label, requirement_text=requirement.text,
                                           record_id=result.record.id, source=source, evidence=text, score=score,
                                           source_url=result.record.source_url))
    return chart


def gather_evidence(query: str, results: list[RankedRecord], snippets_per_record: int = 2,
                    *, comparison: bool = False) -> list[EvidenceSnippet]:
    snippets = []
    for result in results:
        record = result.record
        field = navigation_field(query)
        # Keep fields displayed on the card available to the generator/verifier.
        # Query-ranked prose alone can omit the department, tags or even summary.
        metadata = (f"Department: {record.department or 'Not listed'}. "
                    f"Listed topics: {'; '.join(record.tags) or 'Not listed'}. ")
        snippets.append(EvidenceSnippet(
            record_id=record.id, title=record.title, source_name=record.source_name,
            source_url=record.source_url, source="catalog_profile",
            source_excerpt=metadata[:500] + "\nCatalog summary: " + record.summary[:280],
            matched_fields=["department", "tags", "summary"], relevance_score=result.score,
            last_verified_at=record.last_verified_at,
        ))
        if comparison:
            snippets.append(EvidenceSnippet(
                record_id=record.id, title=record.title, source_name=record.source_name,
                source_url=record.source_url,
                source_excerpt=f"Catalog summary: {record.summary}\nCatalog research tags: {'; '.join(record.tags)}",
                source="comparison_profile", matched_fields=["summary", "tags"],
                relevance_score=result.score, last_verified_at=record.last_verified_at,
            ))
        if field and (url := getattr(record, field)):
            snippets.append(EvidenceSnippet(
                record_id=record.id, title=record.title, source_name=record.source_name,
                source_url=record.source_url, source_excerpt=f"Catalog {field} for {record.title}: {url}",
                source=field, link_url=url, matched_fields=[field], relevance_score=result.score,
                last_verified_at=record.last_verified_at,
            ))
        for source, text, score in rank_candidate_segments(query, record)[:snippets_per_record]:
            snippets.append(EvidenceSnippet(
                record_id=record.id, title=record.title, source_name=record.source_name,
                source_url=record.source_url, source_excerpt=text, source=source,
                matched_fields=[source], relevance_score=result.score, segment_score=score,
                last_verified_at=record.last_verified_at,
            ))
    return snippets


def navigation_field(query: str) -> str | None:
    text = query.casefold()
    if re.search(r"\b(lab|laboratory)\s+(?:websites?|pages?|urls?|links?)\b", text):
        return "lab_url"
    if any(word in text for word in ("register", "registration", "rsvp", "sign up")):
        return "registration_url"
    return None


def answer_evidence(snippets: list[EvidenceSnippet]) -> list[EvidenceSnippet]:
    # One snippet per candidate first: a prolific profile must not crowd out
    # the other person in a comparison. Keep the same bounded set for verification.
    first, remaining, seen = [], [], set()
    for snippet in snippets:
        (remaining if snippet.record_id in seen else first).append(snippet)
        seen.add(snippet.record_id)
    # Destination evidence takes priority for every subject, even at top_k=5.
    links = [s for s in remaining if s.link_url]
    other = [s for s in remaining if not s.link_url]
    budget = max(8, len(first) + len(links))
    return [s.model_copy(update={"source_excerpt": s.source_excerpt[:800]}) for s in (first + links + other)[:budget]]


def build_rag_context(snippets: list[EvidenceSnippet]) -> str:
    return "\n\n---\n\n".join(
        f"Citation: [{s.citation}]({s.source_url})\nTitle: {s.title}\nSource: {s.source}\n"
        f"Last checked: {s.last_verified_at}\nCatalog destination URL: {s.link_url or 'not supplied'}\n"
        f"Evidence: {s.source_excerpt}" for s in snippets
    )
