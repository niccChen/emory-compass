# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

import hashlib
from pathlib import Path

import numpy as np
import pytest

from app.agent.persistent_index import PersistentIndex, build_persistent_index
from app.agent.reranker import LinearReranker, train_reranker
from app.agent.retrieval import tokenize
from app.agent.runtime import AgentRuntime
from app.services.catalog import load_catalog
from app.settings import Settings


ROOT = Path(__file__).resolve().parents[1]


class TestEncoder:
    """Deterministic test double; integration still uses real FAISS and sklearn."""
    model_name = "test-encoder"

    def encode(self, texts):
        matrix = np.zeros((len(texts), 128), dtype=np.float32)
        for i, text in enumerate(texts):
            matrix[i, 0] = 0.01
            for term in tokenize(text):
                matrix[i, int(hashlib.sha256(term.encode()).hexdigest(), 16) % 127 + 1] += 1
        return matrix


@pytest.fixture(scope="session")
def catalog():
    return load_catalog(str(ROOT / "backend/data/seed_catalog.json"))


@pytest.fixture(scope="session")
def assets(tmp_path_factory, catalog):
    root = tmp_path_factory.mktemp("assets")
    encoder = TestEncoder()
    records = catalog.list_all()
    build_persistent_index(records, root / "index", encoder)
    train_reranker(records, ROOT / "backend/data/reranker_training.json", root / "model.joblib", encoder)
    return root, encoder


@pytest.fixture
def runtime(assets, catalog):
    root, encoder = assets
    return AgentRuntime(PersistentIndex(root / "index", encoder, catalog.list_all()),
                        LinearReranker(root / "model.joblib", encoder, catalog.list_all()))


@pytest.fixture
def config():
    # Tests run offline against the bundled JSON catalog, never the live database.
    return Settings(_env_file=None, openai_api_key="", compass_llm_mode="off", compass_catalog_source="json")
