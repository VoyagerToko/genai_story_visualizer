from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np

try:
    import faiss  # type: ignore
except ImportError:  # pragma: no cover
    faiss = None


class VectorStore:
    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension
        self.project_root = Path(__file__).resolve().parents[2]
        self.embeddings_dir = self.project_root / "data" / "embeddings"
        self.embeddings_dir.mkdir(parents=True, exist_ok=True)

        self.index_path = self.embeddings_dir / "faiss.index"
        self.mapping_path = self.embeddings_dir / "mapping.json"
        self.numpy_path = self.embeddings_dir / "vectors.npy"

        self._lock = Lock()
        self.mapping: list[str] = self._load_mapping()
        self.index = self._load_faiss_index()

    def _load_mapping(self) -> list[str]:
        if not self.mapping_path.exists():
            return []
        with self.mapping_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
            return [str(item) for item in data]

    def _save_mapping(self) -> None:
        with self.mapping_path.open("w", encoding="utf-8") as file:
            json.dump(self.mapping, file, ensure_ascii=True, indent=2)

    def _load_faiss_index(self) -> Any | None:
        if faiss is None:
            return None
        if self.index_path.exists():
            return faiss.read_index(str(self.index_path))
        return faiss.IndexFlatL2(self.dimension)

    def _load_numpy_vectors(self) -> np.ndarray:
        if self.numpy_path.exists():
            return np.load(self.numpy_path)
        return np.empty((0, self.dimension), dtype=np.float32)

    def add_embeddings(self, embeddings: np.ndarray, ids: list[str]) -> None:
        vectors = np.asarray(embeddings, dtype=np.float32)
        if vectors.size == 0:
            return
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)

        if vectors.shape[1] != self.dimension:
            raise ValueError(
                f"Embedding dimension mismatch. Expected {self.dimension}, got {vectors.shape[1]}."
            )
        if len(ids) != vectors.shape[0]:
            raise ValueError("IDs count does not match embeddings count.")

        with self._lock:
            if faiss is not None and self.index is not None:
                self.index.add(vectors)
                faiss.write_index(self.index, str(self.index_path))
            else:
                existing = self._load_numpy_vectors()
                merged = np.vstack([existing, vectors]) if existing.size else vectors
                np.save(self.numpy_path, merged)

            self.mapping.extend(ids)
            self._save_mapping()

    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> list[dict[str, Any]]:
        if top_k < 1:
            return []

        query = np.asarray(query_embedding, dtype=np.float32)
        if query.ndim == 1:
            query = query.reshape(1, -1)

        if query.shape[1] != self.dimension:
            raise ValueError(
                f"Query embedding dimension mismatch. Expected {self.dimension}, got {query.shape[1]}."
            )

        with self._lock:
            if not self.mapping:
                return []

            effective_top_k = min(top_k, len(self.mapping))
            rows: list[tuple[int, float]] = []

            if faiss is not None and self.index is not None and self.index.ntotal > 0:
                distances, indices = self.index.search(query, effective_top_k)
                rows = [
                    (int(idx), float(score))
                    for idx, score in zip(indices[0].tolist(), distances[0].tolist())
                ]
            else:
                vectors = self._load_numpy_vectors()
                if vectors.size == 0:
                    return []
                distances = np.linalg.norm(vectors - query, axis=1)
                ordered = np.argsort(distances)[:effective_top_k]
                rows = [(int(idx), float(distances[idx])) for idx in ordered]

            results: list[dict[str, Any]] = []
            for idx, score in rows:
                if idx < 0 or idx >= len(self.mapping):
                    continue
                results.append({
                    "id": self.mapping[idx],
                    "score": score,
                })

            return results


vector_store = VectorStore()
