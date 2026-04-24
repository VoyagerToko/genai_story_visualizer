from __future__ import annotations

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    book_id: str
    filename: str
    chunks_count: int
    text: str


class RetrieveRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


class RetrieveResponse(BaseModel):
    query: str
    chunks: list[str]


class SceneData(BaseModel):
    characters: list[str] = Field(default_factory=list)
    environment: str = ""
    mood: str = ""
    actions: list[str] = Field(default_factory=list)
    camera: str = "wide shot"


class VisualizeRequest(BaseModel):
    text: str
    style: str = "cinematic"
    top_k: int = Field(default=5, ge=1, le=20)
    max_scenes: int = Field(default=3, ge=1, le=10)


class VisualizeScene(BaseModel):
    scene_id: str
    scene: SceneData
    prompt: str
    image: str


class VisualizeResponse(BaseModel):
    context: list[str]
    images: list[str]
    scenes: list[VisualizeScene]


class SceneResponse(BaseModel):
    scene_id: str
    scene: SceneData
    prompt: str
    image: str
    source_text: str
