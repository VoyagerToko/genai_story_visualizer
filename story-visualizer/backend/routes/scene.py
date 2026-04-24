from __future__ import annotations

from fastapi import APIRouter, HTTPException

from db.metadata_store import metadata_store
from models.schemas import SceneData, SceneResponse

router = APIRouter(tags=["scene"])


@router.get("/scene/{scene_id}", response_model=SceneResponse)
async def get_scene(scene_id: str) -> SceneResponse:
    stored = metadata_store.get_scene(scene_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Scene not found.")

    return SceneResponse(
        scene_id=scene_id,
        scene=SceneData(**stored.get("scene", {})),
        prompt=str(stored.get("prompt", "")),
        image=str(stored.get("image", "")),
        source_text=str(stored.get("source_text", "")),
    )
