# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

from __future__ import annotations

import hashlib
import json
from datetime import timezone
from pathlib import Path

import faiss
import pandas as pd

from app.agent.embeddings import Encoder, normalized_matrix
from app.models import OpportunityRecord


def ordered_fingerprint(records: list[OpportunityRecord]) -> str:
    payload = []
    for record in records:
        row = record.model_dump(mode="json")
        # added_on only drives "New for you"; it is not searched, so it must not invalidate the index.
        row.pop("added_on", None)
        # Postgres normalizes timestamptz to UTC; identical instants in a JSON
        # source may use the local Eastern offset. This is not a content change.
        for field in ("event_start", "event_end"):
            if value := getattr(record, field):
                row[field] = value.astimezone(timezone.utc).isoformat()
        payload.append(row)
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def catalog_fingerprint(records: list[OpportunityRecord]) -> str:
    return ordered_fingerprint(sorted(records, key=lambda record: record.id))


def build_persistent_index(records: list[OpportunityRecord], root: Path, encoder: Encoder) -> dict:
    if not records or len({record.id for record in records}) != len(records):
        raise ValueError("Index needs nonempty records with unique IDs.")
    matrix = normalized_matrix(encoder, [record.searchable_text for record in records])
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    root.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(root / "index.faiss"))
    pd.DataFrame({"record_json": [r.model_dump_json() for r in records]}).to_parquet(
        root / "metadata.parquet", index=False,
    )
    manifest = {
        "embedding_model": encoder.model_name, "record_count": len(records),
        "dimension": matrix.shape[1], "catalog_fingerprint": catalog_fingerprint(records),
        "metadata_fingerprint": ordered_fingerprint(records),
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


class PersistentIndex:
    def __init__(self, root: Path, encoder: Encoder, records: list[OpportunityRecord]):
        self.manifest = json.loads((root / "manifest.json").read_text())
        if self.manifest["embedding_model"] != encoder.model_name:
            raise ValueError("Embedding model does not match the persisted index; rebuild assets.")
        if self.manifest["catalog_fingerprint"] != catalog_fingerprint(records):
            raise ValueError("Catalog changed; rebuild the index and reranker before searching.")
        self.encoder = encoder
        self.index = faiss.read_index(str(root / "index.faiss"))
        self.records = [OpportunityRecord.model_validate_json(row) for row in
                        pd.read_parquet(root / "metadata.parquet")["record_json"]]
        if (self.index.d != self.manifest["dimension"] or
                self.index.ntotal != len(self.records) or
                self.index.ntotal != self.manifest["record_count"] or
                ordered_fingerprint(self.records) != self.manifest.get("metadata_fingerprint") or
                catalog_fingerprint(self.records) != self.manifest["catalog_fingerprint"]):
            raise ValueError("Index, metadata and manifest are inconsistent; rebuild assets.")

    def search(self, query: str, top_k: int) -> list[tuple[OpportunityRecord, float]]:
        if top_k <= 0:
            return []
        vector = normalized_matrix(self.encoder, [query])
        if vector.shape[1] != self.index.d:
            raise ValueError("Query embedding dimension does not match the index.")
        scores, ids = self.index.search(vector, min(top_k, len(self.records)))
        return [(self.records[int(i)], float(score)) for score, i in
                zip(scores[0], ids[0], strict=True) if i >= 0]
