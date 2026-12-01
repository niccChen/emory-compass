# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Build the shared FAISS index and fit the three-feature reranker."""
import argparse
import json

from app.agent.embeddings import get_encoder
from app.agent.persistent_index import build_persistent_index
from app.agent.reranker import train_reranker
from app.services.catalog import catalog_for
from app.settings import Settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--training-path", help="Labeled Emory relevance cases in JSON format.")
    args = parser.parse_args()
    settings = Settings()
    records = catalog_for(settings).list_all()
    encoder = get_encoder(settings.compass_embedding_model)
    manifest = build_persistent_index(records, settings.resolve_path(settings.compass_index_dir), encoder)
    metadata = train_reranker(records, settings.resolve_path(args.training_path or settings.compass_training_path),
                             settings.resolve_path(settings.compass_reranker_path), encoder)
    print(json.dumps({"index": manifest, "reranker": metadata}, indent=2))


if __name__ == "__main__":
    main()
