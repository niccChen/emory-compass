# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import json

import faiss
import numpy as np
import pytest

from app.agent.embeddings import normalized_matrix
from app.agent.persistent_index import PersistentIndex
from app.agent.reranker import LinearReranker, feature_matrix, train_reranker


def test_real_faiss_cosine_matches_brute_force(assets, catalog):
    root, encoder = assets
    index = PersistentIndex(root / "index", encoder, catalog.list_all())
    assert isinstance(index.index, faiss.IndexFlatIP)
    query = "information retrieval and web search"
    vectors = normalized_matrix(encoder, [query, *[r.searchable_text for r in index.records]])
    scores = vectors[1:] @ vectors[0]
    recalled = index.search(query, len(index.records))
    assert len(recalled) == len(index.records)
    assert recalled[0][0].id == index.records[int(np.argmax(scores))].id
    assert np.allclose([score for _, score in recalled], sorted(scores, reverse=True))
    assert index.search(query, 0) == []


def test_model_and_catalog_mismatch_cannot_silently_fallback(assets, catalog):
    root, encoder = assets
    changed = [r.model_copy(deep=True) for r in catalog.list_all()]
    changed[0].summary = "Changed source content"
    with pytest.raises(ValueError, match="Catalog changed"):
        PersistentIndex(root / "index", encoder, changed)
    with pytest.raises(ValueError, match="Reranker metadata"):
        LinearReranker(root / "model.joblib", encoder, changed)
    class WrongEncoder:
        model_name = "wrong-embedding-model"
    with pytest.raises(ValueError, match="Embedding model"):
        PersistentIndex(root / "index", WrongEncoder(), catalog.list_all())


def test_trained_model_roundtrip_and_probability_order(assets, catalog):
    root, encoder = assets
    ranker = LinearReranker(root / "model.joblib", encoder, catalog.list_all())
    matrix = feature_matrix("medical informatics", catalog.list_all(), encoder)
    expected = ranker.model.predict_proba(matrix)[:, 1]
    ranked = ranker.rank("medical informatics", catalog.list_all(), 6)
    assert np.allclose([r.score for r in ranked], sorted(expected, reverse=True)[:6])
    assert ranker.model.named_steps["clf"].solver == "liblinear"
    assert ranker.model.named_steps["clf"].C == 4.0
    assert ranker.rank("hello", [], 5) == []


def test_training_rejects_unknown_labels(assets, catalog, tmp_path):
    _, encoder = assets
    training = tmp_path / "invalid.json"
    training.write_text(json.dumps({"label_provenance": "test", "cases": [
        {"query": "test", "candidate_ids": [catalog.list_all()[0].id], "relevant_ids": ["missing-id"]}
    ]}))
    with pytest.raises(ValueError, match="positive and negative"):
        train_reranker(catalog.list_all(), training, tmp_path / "model.joblib", encoder)


def test_same_catalog_order_and_timezone_do_not_require_different_assets(assets, catalog):
    from datetime import timezone
    root, encoder = assets
    records = [r.model_copy(update={field: getattr(r, field).astimezone(timezone.utc)
                                  for field in ("event_start", "event_end") if getattr(r, field)})
               for r in reversed(catalog.list_all())]
    index = PersistentIndex(root / "index", encoder, records)
    ranker = LinearReranker(root / "model.joblib", encoder, records)
    assert index.search("resume", 1)
    assert ranker.rank("resume", records, 1)


def test_metadata_reordering_still_cannot_detach_records_from_vectors(assets, catalog, tmp_path):
    import shutil
    import pandas as pd
    root, encoder = assets
    shutil.copytree(root / "index", tmp_path / "index")
    path = tmp_path / "index" / "metadata.parquet"
    rows = pd.read_parquet(path)
    rows.iloc[::-1].to_parquet(path, index=False)
    with pytest.raises(ValueError, match="inconsistent"):
        PersistentIndex(tmp_path / "index", encoder, catalog.list_all())
