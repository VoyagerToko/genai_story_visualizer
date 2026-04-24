from __future__ import annotations

import hashlib
import os
from typing import Any

import numpy as np
import requests

from utils.cache import TTLCache

EMBEDDING_DIM = 384
_embedding_cache: TTLCache[str, np.ndarray] = TTLCache(ttl_seconds=24 * 3600, max_items=5000)


def _normalized_text_key(text: str) -> str:
    return " ".join(text.strip().split())


def _normalize_vector(vector: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vector)
    if norm == 0:
        return vector.astype(np.float32)
    return (vector / norm).astype(np.float32)


def _fit_vector_dim(vector: np.ndarray) -> np.ndarray:
    flat = np.asarray(vector, dtype=np.float32).flatten()
    if flat.shape[0] == EMBEDDING_DIM:
        return _normalize_vector(flat)
    if flat.shape[0] > EMBEDDING_DIM:
        return _normalize_vector(flat[:EMBEDDING_DIM])

    padded = np.pad(flat, (0, EMBEDDING_DIM - flat.shape[0]))
    return _normalize_vector(padded)


def _build_embedding_url(endpoint: str) -> str:
    cleaned = endpoint.strip().rstrip("/")
    if cleaned.endswith("/embeddings"):
        return cleaned
    if cleaned.endswith("/v1"):
        return f"{cleaned}/embeddings"
    return cleaned


def _fallback_embedding(text: str) -> np.ndarray:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    seed = int.from_bytes(digest[:8], byteorder="big", signed=False)
    rng = np.random.default_rng(seed)
    vector = rng.normal(0, 1, EMBEDDING_DIM)
    return _normalize_vector(vector)


def _parse_remote_embeddings(payload: Any) -> list[np.ndarray] | None:
    if not isinstance(payload, dict):
        return None

    if isinstance(payload.get("data"), list):
        parsed: list[np.ndarray] = []
        for item in payload["data"]:
            if isinstance(item, dict) and isinstance(item.get("embedding"), list):
                parsed.append(_fit_vector_dim(np.asarray(item["embedding"], dtype=np.float32)))
        return parsed or None

    if isinstance(payload.get("embeddings"), list):
        return [_fit_vector_dim(np.asarray(item, dtype=np.float32)) for item in payload["embeddings"]]

    return None


def _remote_embed_texts(texts: list[str]) -> list[np.ndarray] | None:
    endpoint = os.getenv("NEMO_EMBED_ENDPOINT", "").strip()
    if not endpoint:
        return None

    url = _build_embedding_url(endpoint)
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    api_key = os.getenv("NEMO_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    model = os.getenv("NEMO_EMBED_MODEL", "nvidia/nv-embedqa-e5-v5")
    payload = {
        "model": model,
        "input": texts,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        parsed = _parse_remote_embeddings(response.json())
        if not parsed or len(parsed) != len(texts):
            return None
        return parsed
    except Exception:  # noqa: BLE001
        return None


def embed_texts(texts: list[str]) -> np.ndarray:
    if not texts:
        return np.empty((0, EMBEDDING_DIM), dtype=np.float32)

    vectors: list[np.ndarray | None] = [None] * len(texts)
    missing_indices: list[int] = []
    missing_texts: list[str] = []

    for idx, text in enumerate(texts):
        cache_key = _normalized_text_key(text)
        cached = _embedding_cache.get(cache_key)
        if cached is not None:
            vectors[idx] = cached
            continue
        missing_indices.append(idx)
        missing_texts.append(text)

    remote_vectors = _remote_embed_texts(missing_texts) if missing_texts else None

    for offset, idx in enumerate(missing_indices):
        if remote_vectors is not None:
            vector = _fit_vector_dim(remote_vectors[offset])
        else:
            vector = _fallback_embedding(texts[idx])

        vectors[idx] = vector
        _embedding_cache.set(_normalized_text_key(texts[idx]), vector)

    filled = [item if item is not None else _fallback_embedding(texts[i]) for i, item in enumerate(vectors)]
    return np.vstack(filled).astype(np.float32)


def embed(text: str) -> np.ndarray:
    return embed_texts([text])[0]
