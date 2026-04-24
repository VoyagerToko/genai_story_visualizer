from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Any


class MetadataStore:
    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parents[2]
        self.books_dir = self.project_root / "data" / "books"
        self.embeddings_dir = self.project_root / "data" / "embeddings"
        self.outputs_dir = self.project_root / "data" / "outputs"

        self.book_index_file = self.books_dir / "index.json"
        self.chunk_file = self.embeddings_dir / "chunks.json"
        self.scene_file = self.outputs_dir / "scenes.json"
        self.character_file = self.outputs_dir / "character_memory.json"

        self._lock = Lock()
        self._ensure_paths()

    def _ensure_paths(self) -> None:
        self.books_dir.mkdir(parents=True, exist_ok=True)
        self.embeddings_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)

        if not self.book_index_file.exists():
            self._write_json(self.book_index_file, {})
        if not self.chunk_file.exists():
            self._write_json(self.chunk_file, [])
        if not self.scene_file.exists():
            self._write_json(self.scene_file, {})
        if not self.character_file.exists():
            self._write_json(self.character_file, {})

    @staticmethod
    def _read_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def _write_json(path: Path, payload: Any) -> None:
        with path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=True, indent=2)

    def save_book_text(self, book_id: str, filename: str, text: str) -> None:
        book_path = self.books_dir / f"{book_id}.txt"
        book_path.write_text(text, encoding="utf-8")

        with self._lock:
            index = self._read_json(self.book_index_file, {})
            index[book_id] = {
                "filename": filename,
                "text_file": book_path.name,
            }
            self._write_json(self.book_index_file, index)

    def _next_chunk_offset(self, entries: list[dict[str, Any]], book_id: str) -> int:
        max_offset = -1
        for entry in entries:
            if entry.get("book_id") != book_id:
                continue
            chunk_id = str(entry.get("id", ""))
            if ":" not in chunk_id:
                continue
            try:
                max_offset = max(max_offset, int(chunk_id.rsplit(":", maxsplit=1)[-1]))
            except ValueError:
                continue
        return max_offset + 1

    def save_chunks(self, book_id: str, chunks: list[str]) -> list[str]:
        with self._lock:
            entries = self._read_json(self.chunk_file, [])
            start_index = self._next_chunk_offset(entries, book_id)

            chunk_ids: list[str] = []
            for i, chunk in enumerate(chunks, start=start_index):
                chunk_id = f"{book_id}:{i}"
                entries.append({
                    "id": chunk_id,
                    "book_id": book_id,
                    "text": chunk,
                })
                chunk_ids.append(chunk_id)

            self._write_json(self.chunk_file, entries)

        return chunk_ids

    def get_chunks_by_ids(self, chunk_ids: list[str]) -> dict[str, str]:
        entries = self._read_json(self.chunk_file, [])
        by_id = {entry.get("id"): entry.get("text", "") for entry in entries}
        return {chunk_id: by_id[chunk_id] for chunk_id in chunk_ids if chunk_id in by_id}

    def get_all_chunks(self) -> list[dict[str, Any]]:
        return self._read_json(self.chunk_file, [])

    def save_scene(self, scene_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            scenes = self._read_json(self.scene_file, {})
            scenes[scene_id] = payload
            self._write_json(self.scene_file, scenes)

    def get_scene(self, scene_id: str) -> dict[str, Any] | None:
        scenes = self._read_json(self.scene_file, {})
        return scenes.get(scene_id)

    def list_scenes(self) -> dict[str, dict[str, Any]]:
        return self._read_json(self.scene_file, {})

    def save_character_memory(self, character: str, description: str) -> None:
        key = character.strip().lower()
        if not key:
            return

        with self._lock:
            memory = self._read_json(self.character_file, {})
            memory[key] = description.strip()
            self._write_json(self.character_file, memory)

    def get_character_memory(self, character: str | None = None) -> dict[str, str] | str | None:
        memory = self._read_json(self.character_file, {})
        if character is None:
            return memory
        return memory.get(character.strip().lower())


metadata_store = MetadataStore()
