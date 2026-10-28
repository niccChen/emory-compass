import re
from datetime import date

from app.agent.retrieval import STOPWORDS, tokenize
from app.models import EvidenceMatch, EvidenceSnippet, VerificationResult


def _terms(text: str) -> set[str]:
    return {token for token in tokenize(text) if token not in STOPWORDS and len(token) > 2}


def verify_evidence_heuristic(row: EvidenceMatch) -> VerificationResult:
    terms = _terms(row.requirement_text)
    overlap = len(terms & _terms(row.evidence)) / len(terms) if terms else 0.0
    if overlap >= 0.50 and row.score >= 5.0:
        status = "supported"
    elif overlap >= 0.30 and row.score >= 2.0:
        status = "partially_supported"
    else:
        status = "unsupported"
    return VerificationResult(status=status, reason=f"Lexical check only: overlap={overlap:.2f}; BM25={row.score:.2f}.")


def verify_answer_heuristic(answer: str, snippets: list[EvidenceSnippet]) -> VerificationResult:
    if not snippets:
        return VerificationResult(status="unsupported", reason="No retrieved evidence is available to validate an answer.")
    lines = [line for line in answer.splitlines() if line.startswith("- ")]
    content = re.sub(r"\[[^\]]+\]\([^)]+\)", "", "\n".join(lines) or answer)
    terms = _terms(content)
    evidence_terms = set().union(*(_terms(s.source_excerpt + " " + s.title) for s in snippets))
    overlap = len(terms & evidence_terms) / len(terms) if terms else 0.0
    cited = any(f"[{s.citation}]" in answer for s in snippets)
    status = "supported" if overlap >= 0.35 and cited else "partially_supported" if overlap >= 0.18 and cited else "unsupported"
    return VerificationResult(status=status, reason=f"Lexical check only: answer/evidence overlap={overlap:.2f}; semantic support not independently established.")


def enforce_source_checks(answer: str, snippets: list[EvidenceSnippet], decision: VerificationResult) -> VerificationResult:
    allowed_pairs = {(s.citation, str(s.source_url)) for s in snippets}
    citations = set(re.findall(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", answer))
    allowed_urls = {str(s.source_url) for s in snippets} | {str(s.link_url) for s in snippets if s.link_url}
    urls = set(re.findall(r"https?://[^\s)<>]+", answer))
    if not snippets or not (citations & allowed_pairs) or citations - allowed_pairs or urls - allowed_urls:
        return decision.model_copy(update={"status": "unsupported", "reason": "Answer has missing or unrecognized source citations/URLs."})
    if decision.status == "supported" and any((date.today() - s.last_verified_at).days > 365 for s in snippets):
        return decision.model_copy(update={"status": "partially_supported", "reason": "At least one supporting source was checked over one year ago."})
    return decision


def enforce_comparison_claims(answer: str, snippets: list[EvidenceSnippet], decision: VerificationResult) -> VerificationResult:
    """A narrow guard against expertise rankings the catalog does not establish.

    This does not replace semantic review. More tags or longer profiles cannot
    justify claims of broader expertise or a more theoretical/practical approach.
    """
    evidence = " ".join(s.source_excerpt.casefold() for s in snippets)
    text = re.sub(r"\[[^\]]+\]\([^)]+\)", "", answer).casefold()
    for sentence in re.split(r"[.!?\n]", text):
        for match in re.finditer(r"\b(?:broader|narrower|more\s+(?:theoretical|practical|technical))\b", sentence):
            if re.search(r"\b(?:not|cannot|unknown|unclear|unconfirmed)\b", sentence[:match.start()]):
                continue
            if match.group() not in evidence:
                return decision.model_copy(update={"status":"unsupported", "reason":"Comparison introduces an expertise ranking absent from the supplied evidence."})
    return decision
