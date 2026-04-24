from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ChunkRecord:
    id: str
    book_id: str
    text: str


@dataclass
class SceneRecord:
    scene_id: str
    source_text: str
    scene: dict[str, Any]
    prompt: str
    image: str
