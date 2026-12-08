# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from functools import lru_cache
from typing import Protocol

import numpy as np


class Encoder(Protocol):
    model_name: str

    def encode(self, texts: list[str]) -> np.ndarray: ...


class SentenceEncoder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        # A prepared installation must keep working without a model-host request.
        # Download only when the model is not already available in the local cache.
        try:
            self.model = SentenceTransformer(model_name, local_files_only=True)
        except OSError:
            self.model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        # Keep peak memory bounded when a Docker build embeds the whole catalog.
        return np.asarray(self.model.encode(
            texts, normalize_embeddings=True, batch_size=8, show_progress_bar=False,
        ), dtype=np.float32)


@lru_cache(maxsize=4)
def get_encoder(model_name: str) -> SentenceEncoder:
    return SentenceEncoder(model_name)


def normalized_matrix(encoder: Encoder, texts: list[str]) -> np.ndarray:
    matrix = np.asarray(encoder.encode(texts), dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[0] != len(texts) or not np.isfinite(matrix).all():
        raise ValueError("Embedding output has an invalid shape or non-finite values.")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms <= 1e-12):
        raise ValueError("Embedding output contains zero-length vectors.")
    return np.ascontiguousarray(matrix / norms)
