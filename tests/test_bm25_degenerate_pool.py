# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import numpy as np
from rank_bm25 import BM25Okapi

from app.agent.reranker import candidate_bm25_scores
from app.agent.retrieval import tokenize


def _records(catalog, texts):
    template = catalog.list_all()[0]
    return [template.model_copy(update={
        "id": f"synthetic-bm25-{i}", "title": "", "organization": "",
        "department": None, "summary": text, "source_excerpt": "",
        "source_passages": [], "tags": [], "audience": [],
    }) for i, text in enumerate(texts)]


def test_two_documents_do_not_erase_distinguishing_terms(catalog):
    records = _records(catalog, ["robotics", "linguistics"])
    legacy = BM25Okapi([tokenize(r.searchable_text) for r in records])
    assert np.array_equal(legacy.get_scores(["robotics"]), [0, 0])
    repaired = candidate_bm25_scores("robotics", records)
    assert repaired[0] > repaired[1] == 0


def test_negative_common_term_cannot_reward_fewer_matches(catalog):
    records = _records(catalog, ["robotics navigation", "robotics gardening"])
    repaired = candidate_bm25_scores("robotics navigation", records)
    assert repaired[0] > repaired[1] > 0


def test_ordinary_positive_idf_features_are_unchanged(catalog):
    records = _records(catalog, ["robotics navigation", "robotics gardening", "linguistics phonetics"])
    tokens = tokenize("robotics navigation")
    legacy = BM25Okapi([tokenize(r.searchable_text) for r in records])
    assert legacy.idf["navigation"] > 0
    assert np.array_equal(candidate_bm25_scores("robotics navigation", records), legacy.get_scores(tokens))


def test_missing_terms_and_empty_candidates_do_not_create_matches(catalog):
    records = _records(catalog, ["robotics", "linguistics"])
    assert np.array_equal(candidate_bm25_scores("chemistry", records), [0, 0])
    assert candidate_bm25_scores("chemistry", []).size == 0


def test_single_record_scores_remain_finite(catalog):
    scores = candidate_bm25_scores("robotics", _records(catalog, ["robotics"]))
    assert np.isfinite(scores).all()
    assert scores[0] > 0
