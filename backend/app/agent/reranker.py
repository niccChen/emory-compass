# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from __future__ import annotations

import json
import math
from pathlib import Path

import joblib
import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.agent.embeddings import Encoder, normalized_matrix
from app.agent.persistent_index import catalog_fingerprint
from app.agent.retrieval import STOPWORDS, tokenize
from app.models import OpportunityRecord, RankedRecord


FEATURE_NAMES = ["dense_score", "bm25_score", "field_lexical_score"]
FIELD_WEIGHTS = {"title": 0.15, "summary": 0.30, "passages": 0.55}


def normalize_scores(values) -> np.ndarray:
    values = np.asarray(values, dtype=np.float32)
    span = float(np.ptp(values))
    return np.ones_like(values) if span < 1e-9 else (values - values.min()) / span


def lexical_match(query: str, text: str) -> float:
    terms = {t for t in tokenize(query) if t not in STOPWORDS and len(t) > 2}
    content = {t for t in tokenize(text) if t not in STOPWORDS and len(t) > 2}
    weight = lambda t: 1.0 + 0.1 * max(len(t) - 4, 0)
    denominator = sum(weight(t) for t in terms)
    overlap = sum(weight(t) for t in terms & content) / denominator if denominator else 0.0
    tokens = [t for t in tokenize(query) if t not in STOPWORDS and len(t) > 2]
    phrases = list(dict.fromkeys(" ".join(tokens[i:i + size]) for size in (4, 3, 2)
                                for i in range(len(tokens) - size + 1)))[:20]
    weights = [1.0 + 0.25 * (len(p.split()) - 2) for p in phrases]
    haystack = " ".join(text.lower().split())
    phrase_score = sum(w for p, w in zip(phrases, weights) if p in haystack) / sum(weights) if weights else 0.0
    return 0.7 * overlap + 0.3 * phrase_score


def candidate_bm25_scores(query: str, records: list[OpportunityRecord]) -> np.ndarray:
    """Keep ordinary Okapi features; repair pools with no positive query IDF.

    In a two-record pool, unique terms have IDF zero and shared terms may
    have negative IDF. Min/max scaling then turns a worse match into 1.0.
    Use Lucene's positive IDF convention only in this degenerate regime,
    leaving the existing learned model's ordinary features unchanged.
    """
    if not records:
        return np.empty(0, dtype=np.float32)
    corpus = [tokenize(r.searchable_text) or [""] for r in records]
    bm25 = BM25Okapi(corpus)
    tokens = tokenize(query)
    matched = set(tokens) & bm25.idf.keys()
    if matched and not any(bm25.idf[term] > 0 for term in matched):
        for term in matched:
            df = sum(term in frequencies for frequencies in bm25.doc_freqs)
            bm25.idf[term] = math.log1p((len(corpus) - df + 0.5) / (df + 0.5))
    return bm25.get_scores(tokens)


def feature_matrix(query: str, records: list[OpportunityRecord], encoder: Encoder) -> np.ndarray:
    if not records:
        return np.empty((0, len(FEATURE_NAMES)), dtype=np.float32)
    vectors = normalized_matrix(encoder, [query, *[r.searchable_text for r in records]])
    dense = np.clip(vectors[1:] @ vectors[0], -1.0, 1.0)
    bm25 = candidate_bm25_scores(query, records)
    lexical = []
    for record in records:
        fields = {"title": record.title, "summary": record.summary,
                  "passages": " ".join([record.source_excerpt, *record.source_passages])}
        lexical.append(sum(FIELD_WEIGHTS[name] * lexical_match(query, text) for name, text in fields.items()))
    return np.column_stack([normalize_scores(dense), normalize_scores(bm25), normalize_scores(lexical)])


def train_reranker(records: list[OpportunityRecord], training_path: Path, model_path: Path, encoder: Encoder) -> dict:
    dataset = json.loads(training_path.read_text())
    by_id = {record.id: record for record in records}
    matrices, labels = [], []
    cases = dataset["cases"]
    if not cases:
        raise ValueError("Training cases cannot be empty.")
    for case in cases:
        ids = case["candidate_ids"]
        positives = set(case["relevant_ids"])
        if (not ids or len(set(ids)) != len(ids) or not set(ids) <= by_id.keys()
                or not positives or not positives < set(ids)):
            raise ValueError("Each training case needs unique known candidates, positive and negative labels.")
        matrices.append(feature_matrix(case["query"], [by_id[i] for i in ids], encoder))
        labels.extend(int(i in positives) for i in ids)
    model = Pipeline([
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(max_iter=2000, solver="liblinear", C=4.0,
                                   class_weight=None, random_state=0)),
    ])
    model.fit(np.concatenate(matrices), np.asarray(labels, dtype=np.int32))
    metadata = {
        "embedding_model": encoder.model_name, "feature_names": FEATURE_NAMES,
        "field_weights": FIELD_WEIGHTS, "solver": "liblinear", "c_value": 4.0,
        "catalog_fingerprint": catalog_fingerprint(records), "training_cases": len(cases),
        "training_rows": len(labels), "label_provenance": dataset["label_provenance"],
    }
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    model_path.with_suffix(".json").write_text(json.dumps(metadata, indent=2))
    return metadata


class LinearReranker:
    def __init__(self, model_path: Path, encoder: Encoder, records: list[OpportunityRecord]):
        self.metadata = json.loads(model_path.with_suffix(".json").read_text())
        expected = {"embedding_model": encoder.model_name, "feature_names": FEATURE_NAMES,
                    "field_weights": FIELD_WEIGHTS, "catalog_fingerprint": catalog_fingerprint(records)}
        if any(self.metadata.get(k) != value for k, value in expected.items()):
            raise ValueError("Reranker metadata does not match this catalog/model/feature schema; retrain assets.")
        self.model = joblib.load(model_path)
        self.encoder = encoder

    def rank(self, query: str, records: list[OpportunityRecord], top_k: int) -> list[RankedRecord]:
        if not records:
            return []
        matrix = feature_matrix(query, records, self.encoder)
        probabilities = self.model.predict_proba(matrix)[:, 1]
        query_terms = set(tokenize(query)) - STOPWORDS
        results = [RankedRecord(
            record=record, score=float(score),
            features=dict(zip(FEATURE_NAMES, map(float, row))),
            matched_terms=sorted(query_terms & set(tokenize(record.searchable_text))),
        ) for record, score, row in zip(records, probabilities, matrix, strict=True)]
        return sorted(results, key=lambda result: result.score, reverse=True)[:top_k]
