# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from functools import lru_cache

from app.agent.embeddings import get_encoder
from app.agent.persistent_index import PersistentIndex
from app.agent.reranker import LinearReranker
from app.services.catalog import CatalogRepository


class AssetError(RuntimeError):
    pass


class AgentRuntime:
    def __init__(self, index: PersistentIndex, reranker: LinearReranker):
        self.index = index
        self.reranker = reranker


@lru_cache(maxsize=4)
def load_runtime(catalog: CatalogRepository, index_dir: str, model_path: str, embedding_model: str) -> AgentRuntime:
    """Cached per repository object; catalogs are themselves cached, so this loads once per source."""
    from pathlib import Path

    root, model = Path(index_dir), Path(model_path)
    paths = [root / "index.faiss", root / "manifest.json", root / "metadata.parquet", model, model.with_suffix(".json")]
    if not all(path.is_file() for path in paths):
        raise AssetError("Agent assets are missing. Run PYTHONPATH=backend python -m app.agent.prepare_assets, then restart the API.")
    records = catalog.list_all()
    try:
        encoder = get_encoder(embedding_model)
        return AgentRuntime(PersistentIndex(root, encoder, records), LinearReranker(model, encoder, records))
    except (OSError, ValueError, KeyError) as exc:
        raise AssetError("Agent assets could not be loaded. Rebuild assets for the configured catalog and embedding model, then restart the API.") from exc
