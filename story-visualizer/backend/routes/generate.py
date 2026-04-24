from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException

from db.metadata_store import metadata_store
from models.schemas import SceneData, VisualizeRequest, VisualizeResponse, VisualizeScene
from services.diffusion_service import generate_image
from services.llm_service import convert_story_to_scenes
from services.prompt_builder import build_prompt
from services.rag_service import retrieve_context

router = APIRouter(tags=["generate"])


def _coerce_scene(raw_scene: dict[str, Any]) -> SceneData:
    raw_characters = raw_scene.get("characters", [])
    if isinstance(raw_characters, str):
        characters = [raw_characters]
    elif isinstance(raw_characters, list):
        characters = [str(item) for item in raw_characters]
    else:
        characters = ["unknown character"]

    raw_actions = raw_scene.get("actions", [])
    if isinstance(raw_actions, str):
        actions = [raw_actions]
    elif isinstance(raw_actions, list):
        actions = [str(item) for item in raw_actions]
    else:
        actions = ["observe"]

    return SceneData(
        characters=characters,
        environment=str(raw_scene.get("environment", "undefined setting")),
        mood=str(raw_scene.get("mood", "neutral")),
        actions=actions,
        camera=str(raw_scene.get("camera", "wide shot")),
    )


@router.post("/visualize", response_model=VisualizeResponse)
async def visualize_text(payload: VisualizeRequest) -> VisualizeResponse:
    selected_text = payload.text.strip()
    if not selected_text:
        raise HTTPException(status_code=400, detail="Text selection is empty.")

    context_chunks = retrieve_context(selected_text, top_k=payload.top_k)
    raw_scenes = convert_story_to_scenes(
        selected_text,
        context_chunks,
        max_scenes=payload.max_scenes,
    )

    scene_items: list[VisualizeScene] = []
    image_urls: list[str] = []

    for raw_scene in raw_scenes:
        scene = _coerce_scene(raw_scene)
        prompt = build_prompt(scene.model_dump(), context_chunks, style=payload.style)
        image_url = generate_image(prompt)
        scene_id = str(uuid.uuid4())

        metadata_store.save_scene(
            scene_id,
            {
                "scene": scene.model_dump(),
                "prompt": prompt,
                "image": image_url,
                "source_text": selected_text,
            },
        )

        scene_items.append(
            VisualizeScene(
                scene_id=scene_id,
                scene=scene,
                prompt=prompt,
                image=image_url,
            )
        )
        image_urls.append(image_url)

    return VisualizeResponse(
        context=context_chunks,
        images=image_urls,
        scenes=scene_items,
    )
