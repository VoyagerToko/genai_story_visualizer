from __future__ import annotations

import re

from db.metadata_store import metadata_store
from db.vector_store import vector_store
from services.embedding_service import embed, embed_texts
from utils.chunking import chunk_text


_STOPWORDS = {
    "the",
    "and",
    "that",
    "with",
    "from",
    "this",
    "have",
    "were",
    "their",
    "there",
    "then",
    "into",
    "about",
    "would",
    "could",
    "after",
    "before",
}


def _tokenize(value: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z]{3,}", value.lower())
    return [token for token in tokens if token not in _STOPWORDS]


def _lexical_retrieve_context(query: str, top_k: int) -> list[str]:
    query_tokens = set(_tokenize(query))
    if not query_tokens:
        return []

    scored: list[tuple[float, str]] = []
    for item in metadata_store.get_all_chunks():
        chunk_text = str(item.get("text", ""))
        chunk_tokens = set(_tokenize(chunk_text))
        if not chunk_tokens:
            continue

        overlap = query_tokens.intersection(chunk_tokens)
        if not overlap:
            continue

        # Sorensen-Dice overlap for quick lexical relevance.
        score = (2 * len(overlap)) / (len(query_tokens) + len(chunk_tokens))
        scored.append((score, chunk_text))

    scored.sort(key=lambda item: item[0], reverse=True)

    lexical_chunks: list[str] = []
    for _, chunk in scored:
        if chunk not in lexical_chunks:
            lexical_chunks.append(chunk)
        if len(lexical_chunks) >= top_k:
            break

    return lexical_chunks


def ingest_book(book_id: str, text: str, chunk_size: int = 300) -> int:
    chunks = chunk_text(text, size=chunk_size)
    if not chunks:
        return 0

    chunk_ids = metadata_store.save_chunks(book_id, chunks)
    embeddings = embed_texts(chunks)
    vector_store.add_embeddings(embeddings, chunk_ids)
    return len(chunks)


def retrieve_context(query: str, top_k: int = 5) -> list[str]:
    semantic_chunks: list[str] = []

    try:
        query_embedding = embed(query)
        results = vector_store.search(query_embedding, top_k=top_k)
        ordered_ids = [item["id"] for item in results]
        chunks_by_id = metadata_store.get_chunks_by_ids(ordered_ids)
        semantic_chunks = [chunks_by_id[chunk_id] for chunk_id in ordered_ids if chunk_id in chunks_by_id]
    except Exception:  # noqa: BLE001
        semantic_chunks = []

    lexical_chunks = _lexical_retrieve_context(query, top_k=top_k)

    merged: list[str] = []
    for chunk in semantic_chunks + lexical_chunks:
        if chunk and chunk not in merged:
            merged.append(chunk)
        if len(merged) >= top_k:
            break

    if merged:
        return merged

    # Last fallback: return earliest chunks so generation still has context.
    all_chunks = metadata_store.get_all_chunks()
    return [str(item.get("text", "")) for item in all_chunks[:top_k] if item.get("text")]


def retrieve_character_memory(characters: list[str]) -> dict[str, str]:
    memory: dict[str, str] = {}
    for character in characters:
        description = metadata_store.get_character_memory(character)
        if isinstance(description, str) and description:
            memory[character] = description
    return memory
