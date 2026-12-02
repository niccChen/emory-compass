# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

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


ADVICE = re.compile(
    r"\b(?:make\s+sure|be\s+sure|don'?t\s+forget|do\s+not\s+forget|remember\s+to|you\s+should|you\s+may\s+want\s+to|"
    r"you\s+might\s+want\s+to|we\s+recommend|i\s+recommend|it\s+is\s+recommended|"
    r"it'?s\s+(?:important|a\s+good\s+idea|wise|helpful|best|recommended)\s+to|"
    r"it\s+is\s+(?:important|a\s+good\s+idea|wise|helpful|best)\s+to|consider\s+\w+ing)\b|建议(?:你|您)|记得|务必",
    re.I)
ADVICE_WORDS = {"make", "sure", "forget", "remember", "should", "may", "might", "want", "recommend", "recommended",
                "important", "good", "idea", "wise", "helpful", "best", "consider", "you", "your", "it's", "its", "any",
                "also", "while", "that", "this", "can", "will", "would", "could", "not", "don't"}


def strip_unsupported_advice(text: str, evidence: str) -> str:
    """Drop advice sentences whose content is not in the cited evidence.

    The answer writer sometimes appends general tips (\"make sure to
    register\", \"include internships\") under a catalog citation. A citation
    must mean the catalog says it, so unsupported advice is removed rather than
    attributed to Emory. Factual sentences are left to the verifier.
    """
    evidence_terms = {t.rstrip("s") for t in _terms(evidence)}
    kept = []
    for sentence in re.split(r"(?<=[.!?。！？])\s+", text.strip()):
        if ADVICE.search(sentence):
            terms = {t.rstrip("s") for t in _terms(sentence)} - ADVICE_WORDS
            cjk = not terms and re.search(r"[\u3400-\u9fff]", sentence)
            if cjk or not terms or len(terms & evidence_terms) / len(terms) < 0.6:
                continue
        kept.append(sentence)
    return " ".join(kept).strip()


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
    """Narrow guards for catalog overclaims, including unsolicited comparisons.

    This does not replace semantic review. More tags or longer profiles cannot
    justify claims of broader expertise or a more theoretical/practical approach.
    Duplicate snippets, generic locations and topic omissions do not establish
    independent corroboration, office/lab semantics or absent expertise.
    """
    evidence = " ".join(s.source_excerpt.casefold() for s in snippets)
    text = re.sub(r"\[[^\]]+\]\([^)]+\)", "", answer).casefold()
    sources = {str(s.source_url) for s in snippets}
    for sentence in re.split(r"[.!?\n]", text):
        praise = re.search(r"\b(?:significant\s+(?:contributions?|research)|leading researchers?|world.class|renowned)\b|显著|杰出贡献|顶尖|卓越", sentence)
        if praise and praise.group() not in evidence:
            return decision.model_copy(update={"status":"unsupported", "reason":"Research prestige or contribution claims are not established by the supplied catalog."})
        negative_expertise = re.search(r"\b(?:does|do)\s+not\s+(?:(?:specifically|primarily|currently)\s+)?(?:emphasize|study|research|focus on|work on|address|include)\b|不研究|不涉及", sentence)
        if negative_expertise and negative_expertise.group() not in evidence:
            return decision.model_copy(update={"status":"unsupported", "reason":"Missing listed interests do not establish negative expertise claims."})
        unsupported_absence = re.search(r"\b(?:has|have)\s+not\s+confirmed\b|\bfocus\s+is\s+less\b|\bless\s+(?:focused|emphasis)\b", sentence)
        if (unsupported_absence and unsupported_absence.group() not in evidence
                and not re.search(r"\b(?:catalog|listing|supplied evidence)\b", sentence)):
            return decision.model_copy(update={"status":"unsupported", "reason":"Catalog omissions do not establish statements by faculty or relative research emphasis."})
        if re.search(r"\bcurrently on sabbatical\b", sentence) and 'currently on sabbatical' not in evidence:
            return decision.model_copy(update={"status":"unsupported", "reason":"An undated sabbatical note does not establish current whereabouts."})
        denied_times = re.search(r"\b(?:source|catalog|listing|evidence)\b.{0,35}\b(?:does not|doesn't|cannot)\b.{0,25}\b(?:confirm|provide|specify|state)\b.{0,25}\btimes?\b", sentence)
        if (denied_times and len({s.record_id for s in snippets}) == 1
                and 'event starts:' in evidence and 'event ends:' in evidence):
            return decision.model_copy(update={"status":"unsupported", "reason":"The supplied event evidence explicitly includes the scheduled times."})
        # A shared scientific topic must be present for EACH compared subject;
        # unioning the two profiles can incorrectly transfer one person's topic.
        def shared_terms(value):
            value = re.sub(r"\b(?:neuronal|neurons?|neuroscience|neuroethology)\b", "neural", value)
            return {word.rstrip('s') for word in _terms(value)} - {'research', 'function', 'system', 'topic', 'field', 'area', 'work'}

        for shared in re.finditer(r"\b(?:shared?|sharing)\s+(?:an?\s+)?interests?\s+in\s+([^,;.!?]+)", sentence):
            subjects = {snippet.record_id for snippet in snippets}
            required = shared_terms(shared.group(1))
            if len(subjects) > 1 and required and any(
                    not required <= shared_terms(" ".join(s.source_excerpt.casefold() for s in snippets if s.record_id == subject))
                    for subject in subjects):
                return decision.model_copy(update={"status":"unsupported", "reason":"A claimed shared research topic is not established for every compared subject."})
        faculty_location = re.search(r"\b(?:labs?|laboratory|office)\s+(?:is\s+)?(?:located|in|at)\b", sentence)
        if (faculty_location and any(s.record_id.startswith('faculty-') for s in snippets)
                and not re.search(r"\b(?:labs?|laboratory|office)\s*(?:(?:is\s+)?(?:located|in|at)|:)\b", evidence)):
            return decision.model_copy(update={"status":"unsupported", "reason":"A generic faculty location cannot be relabeled as an office or lab."})
        if (len(sources) < 2 and re.search(r"\b(?:(?:multiple|several|independent)\s+sources?|both\s+(?:evidence\s+)?sources?)\b|多个来源|多方来源|独立来源", sentence)
                and not re.search(r"\b(?:not|cannot|unknown|unclear|unconfirmed)\b|无法|未能|没有", sentence)):
            return decision.model_copy(update={"status":"unsupported", "reason":"Repeated snippets from one URL do not establish multiple-source corroboration."})
        for match in re.finditer(r"\b(?:broader|narrower|more\s+(?:theoretical|practical|technical))\b", sentence):
            if re.search(r"\b(?:not|cannot|unknown|unclear|unconfirmed)\b", sentence[:match.start()]):
                continue
            if match.group() not in evidence:
                return decision.model_copy(update={"status":"unsupported", "reason":"Comparison introduces an expertise ranking absent from the supplied evidence."})
        if re.search(r"更广泛|更宽泛|更全面|更狭窄|更偏理论|更偏实践", sentence):
            if not re.search(r"无法|不能|并不|未能|不代表|未知", sentence) and not any(
                    word in evidence for word in re.findall(r"更广泛|更宽泛|更全面|更狭窄|更偏理论|更偏实践", sentence)):
                return decision.model_copy(update={"status":"unsupported", "reason":"Comparative breadth is absent from the supplied evidence."})
    return decision
