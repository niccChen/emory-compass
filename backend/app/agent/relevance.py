"""Conservative abstention gate, separate from candidate-relative ranking scores."""
import re

from app.agent.embeddings import normalized_matrix
from app.agent.planner import DEPARTMENTS, canonical_department
from app.agent.retrieval import STOPWORDS

# These are bootstrap cutoffs, not calibrated probabilities. Keep them independent
# of the reranker's min/max-normalized features and illustrative training labels.
MIN_SEMANTIC_SIMILARITY = 0.50
MIN_TERM_COVERAGE = 0.60
GENERIC = STOPWORDS | set("""who what any some all about interested interest interests
professor professors faculty researcher researchers research researching researches
study studying studies working works work focusing focuses focused focus on
lab labs laboratory laboratories opportunity opportunities record records
academic career event events seminar seminars colloquium upcoming future
this next week university department departments in within belonging
can could would like get give list browse see find show tell looking
compare comparison top two difference differences between among previous
one ones also includes include has have handles covers mentions
help write us my their our your it they does do that its s""".split())
ALIASES = {"nlp": "natural language processing", "ml": "machine learning",
           "ai": "artificial intelligence", "cv": "computer vision"}


def lexical_text(text):
    """Normalize optimization terminology without treating bare 'optimal' as evidence.

    Keep the object in optimal-allocation/control phrases so a specific request
    still needs its other terms. This normalization affects lexical coverage only.
    """
    text = text.casefold()
    text = re.sub(r"\boptim(?:iz|is)(?:ation|ations|e|es|ed|ing)\b", "optimization", text)
    text = re.sub(r"\boptimal(?=\s+(?:allocation|control|transport|scheduling)\b)",
                  "optimization", text)
    return text


def topic_query(query, filters):
    text = " ".join(query.casefold().split())
    # Remove only departments that were actually interpreted as hard filters.
    aliases = [alias for name in filters.departments
               for alias in DEPARTMENTS.get(canonical_department(name), (name,))]
    for alias in sorted(aliases, key=len, reverse=True):
        text = re.sub(r"\b" + re.escape(alias) + r"\b", " ", text)
    for alias, expansion in ALIASES.items():
        text = re.sub(r"\b" + alias + r"\b", expansion, text)
    return " ".join(t for t in re.findall(r"[^\W_]+", text) if t not in GENERIC)


def relevant_records(query, records, filters, encoder):
    """Return eligible candidates before top-k, so rejected hits cannot fill slots.

    Pure department/type browsing has no residual topic and needs no extra gate.
    Semantic matching permits paraphrases; term coverage permits specific names
    and technical phrases without requiring a high whole-profile similarity.
    """
    topic = topic_query(query, filters)
    if not topic or not records:
        return records
    texts = [" ".join([r.title, r.summary, " ".join(r.tags), r.source_excerpt,
                       " ".join(r.source_passages)]) for r in records]
    vectors = normalized_matrix(encoder, [topic, *texts])
    similarities = vectors[1:] @ vectors[0]
    lexical_topic = lexical_text(topic)
    terms = set(lexical_topic.split())
    kept = []
    for record, text, similarity in zip(records, texts, similarities, strict=True):
        for alias, expansion in ALIASES.items():
            text = re.sub(r"\b" + alias + r"\b", expansion, text, flags=re.I)
        text = lexical_text(text)
        content = set(re.findall(r"[^\W_]+", text))
        coverage = len(terms & content) / len(terms)
        # A multi-topic request can have useful partial matches, but one shared
        # word in a two-word topic (e.g. quantum archaeology) is insufficient.
        tokens = lexical_topic.split()
        normalized_text = " ".join(re.findall(r"[^\W_]+", text.casefold()))
        phrase_match = any(" ".join(tokens[i:i + 2]) in normalized_text
                           for i in range(len(tokens) - 1))
        partial_topic = len(terms) >= 3 and coverage >= 0.5 and phrase_match
        if coverage >= MIN_TERM_COVERAGE or partial_topic or similarity >= MIN_SEMANTIC_SIMILARITY:
            kept.append(record)
    return kept
