from __future__ import annotations

import json
import os
import re
from typing import Any

import requests


_NON_CHARACTER_WORDS = {
    "chapter",
    "scene",
    "title",
    "part",
    "the",
    "a",
    "an",
    "mr",
    "mrs",
    "sir",
    "good",
    "known",
    "sold",
}


_ENVIRONMENT_KEYWORDS: dict[str, list[str]] = {
    "seaside pier": ["pier", "shore", "beach", "harbor", "dock", "ocean", "sea"],
    "forest": ["forest", "woods", "tree", "grove", "jungle"],
    "city street": ["street", "avenue", "city", "traffic", "sidewalk", "alley"],
    "village": ["village", "hut", "cottage", "town"],
    "mountains": ["mountain", "hill", "valley", "cliff"],
    "desert": ["desert", "dune", "sand"],
    "castle interior": ["castle", "hall", "throne", "chamber"],
    "interior room": ["room", "indoors", "kitchen", "bedroom", "office", "shop"],
}


def _chat_completion_url(endpoint: str) -> str:
    cleaned = endpoint.strip().rstrip("/")
    if cleaned.endswith("/chat/completions"):
        return cleaned
    if cleaned.endswith("/v1"):
        return f"{cleaned}/chat/completions"
    return cleaned


def _extract_json_from_text(text: str) -> Any | None:
    # Try fenced JSON first.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        candidate = fenced.group(1).strip()
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    # Then try the raw string and the first JSON-looking object/array.
    for candidate in [text.strip()] + re.findall(r"(\[[\s\S]*?\]|\{[\s\S]*?\})", text):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    return None


def _normalize_character_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z\s'-]", "", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def _pick_environment(text: str) -> str:
    lowered = text.lower()
    best_environment = "interior room"
    best_score = 0

    for environment, keywords in _ENVIRONMENT_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in lowered)
        if score > best_score:
            best_score = score
            best_environment = environment

    return best_environment


def _pick_mood(text: str) -> str:
    mood_keywords = {
        "mysterious": ["mysterious", "shadow", "unknown", "fog", "hidden", "strange"],
        "tense": ["tense", "fear", "panic", "danger", "storm", "threat", "cold"],
        "peaceful": ["calm", "peaceful", "gentle", "quiet", "soft", "warm"],
        "joyful": ["happy", "laugh", "joy", "celebrate", "smile", "bright"],
        "melancholic": ["sad", "silent", "lonely", "grief", "sorrow", "dark"],
    }
    lowered = text.lower()
    for mood, keywords in mood_keywords.items():
        if any(keyword in lowered for keyword in keywords):
            return mood
    return "neutral"


def _extract_characters(text: str) -> list[str]:
    names = re.findall(r"\b(?:[A-Z][a-z]{2,})(?:\s+[A-Z][a-z]{2,})?\b", text)
    deduped: list[str] = []
    seen: set[str] = set()

    for name in names:
        normalized = _normalize_character_name(name)
        if not normalized:
            continue

        first_word = normalized.split()[0].lower()
        if first_word in _NON_CHARACTER_WORDS:
            continue

        lowered = normalized.lower()
        if lowered in seen:
            continue

        seen.add(lowered)
        deduped.append(normalized)

    return deduped[:4] or ["unknown character"]


def _extract_actions(text: str) -> list[str]:
    verb_map = {
        "walking": ["walk", "walking", "walked"],
        "running": ["run", "running", "ran", "sprint"],
        "observing": ["look", "watch", "stare", "glance", "observe"],
        "speaking": ["say", "said", "speak", "spoke", "whisper", "reply"],
        "searching": ["search", "seek", "looking for", "scan"],
        "waiting": ["wait", "pause", "linger"],
        "fighting": ["fight", "strike", "attack", "battle"],
        "holding": ["hold", "grip", "carry"],
    }

    lowered = text.lower()
    actions: list[str] = []
    for action, keywords in verb_map.items():
        if any(keyword in lowered for keyword in keywords):
            actions.append(action)

    if not actions and '"' in text:
        actions.append("speaking")

    return actions[:3] or ["observing"]


def _pick_camera(text: str, character_count: int) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ["face", "eyes", "whisper", "close", "detail"]):
        return "close-up"
    if character_count >= 3:
        return "wide shot"
    if any(token in lowered for token in ["chase", "run", "battle", "rush"]):
        return "tracking shot"
    return "medium shot"


def _sanitize_scene(scene: dict[str, Any]) -> dict[str, Any]:
    raw_characters = scene.get("characters", [])
    if isinstance(raw_characters, str):
        characters = [raw_characters]
    elif isinstance(raw_characters, list):
        characters = [str(item) for item in raw_characters]
    else:
        characters = ["unknown character"]

    cleaned_characters: list[str] = []
    for character in characters:
        normalized = _normalize_character_name(character)
        if not normalized:
            continue
        if normalized.split()[0].lower() in _NON_CHARACTER_WORDS:
            continue
        if normalized.lower() not in {item.lower() for item in cleaned_characters}:
            cleaned_characters.append(normalized)

    raw_actions = scene.get("actions", [])
    if isinstance(raw_actions, str):
        actions = [raw_actions]
    elif isinstance(raw_actions, list):
        actions = [str(item) for item in raw_actions]
    else:
        actions = ["observing"]

    actions = [re.sub(r"\s+", " ", action.strip()) for action in actions if action.strip()]

    return {
        "characters": cleaned_characters[:4] or ["unknown character"],
        "environment": str(scene.get("environment", "interior room")).strip() or "interior room",
        "mood": str(scene.get("mood", "neutral")).strip() or "neutral",
        "actions": actions[:3] or ["observing"],
        "camera": str(scene.get("camera", "medium shot")).strip() or "medium shot",
    }


def _build_local_scene(text: str, context_chunks: list[str]) -> dict[str, Any]:
    joined = " ".join([text] + context_chunks[:1])
    characters = _extract_characters(joined)
    return _sanitize_scene({
        "characters": characters,
        "environment": _pick_environment(joined),
        "mood": _pick_mood(joined),
        "actions": _extract_actions(joined),
        "camera": _pick_camera(joined, len(characters)),
    })


def _remote_scene_structuring(text: str, context_chunks: list[str], max_scenes: int) -> list[dict[str, Any]] | None:
    endpoint = os.getenv("LLM_SCENE_ENDPOINT", "").strip()
    if not endpoint:
        return None

    url = _chat_completion_url(endpoint)
    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    model = os.getenv("LLM_SCENE_MODEL", "meta/llama-3.1-70b-instruct")
    compact_context = "\n\n".join(chunk.strip()[:500] for chunk in context_chunks[:3])
    user_text = text.strip()[:3000]

    system_prompt = (
        "You convert story excerpts into visual scene specs for image generation. "
        "Output strict JSON only, with a top-level key 'scenes'."
    )
    user_prompt = (
        f"Create up to {max_scenes} scenes. "
        "Each scene must include fields: characters (array), environment (string), mood (string), "
        "actions (array), camera (string). Keep values concrete and visual.\n\n"
        f"Context:\n{compact_context}\n\nSelected text:\n{user_text}"
    )

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "top_p": 0.9,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=90)
        response.raise_for_status()
        body = response.json()

        if isinstance(body, dict) and isinstance(body.get("choices"), list) and body["choices"]:
            choice = body["choices"][0]
            if isinstance(choice, dict):
                message = choice.get("message", {})
                if isinstance(message, dict) and isinstance(message.get("content"), str):
                    parsed = _extract_json_from_text(message["content"])
                    if isinstance(parsed, dict) and isinstance(parsed.get("scenes"), list):
                        return [_sanitize_scene(item) for item in parsed["scenes"] if isinstance(item, dict)]
                    if isinstance(parsed, list):
                        return [_sanitize_scene(item) for item in parsed if isinstance(item, dict)]

        if isinstance(body, list):
            return [_sanitize_scene(item) for item in body if isinstance(item, dict)]

        if isinstance(body, dict):
            if isinstance(body.get("scenes"), list):
                return [_sanitize_scene(item) for item in body["scenes"] if isinstance(item, dict)]
            if isinstance(body.get("content"), str):
                parsed = _extract_json_from_text(body["content"])
                if isinstance(parsed, list):
                    return [_sanitize_scene(item) for item in parsed if isinstance(item, dict)]
                if isinstance(parsed, dict) and isinstance(parsed.get("scenes"), list):
                    return [_sanitize_scene(item) for item in parsed["scenes"] if isinstance(item, dict)]

        return None
    except Exception:  # noqa: BLE001
        return None


def convert_story_to_scenes(text: str, context_chunks: list[str], max_scenes: int = 3) -> list[dict[str, Any]]:
    remote = _remote_scene_structuring(text, context_chunks, max_scenes=max_scenes)
    if remote:
        return remote[:max_scenes]

    segments = [segment.strip() for segment in re.split(r"(?<=[.!?])\s+", text) if segment.strip()]
    if not segments:
        segments = [text.strip()]

    scenes: list[dict[str, Any]] = []
    for segment in segments[:max_scenes]:
        scenes.append(_build_local_scene(segment, context_chunks))

    return scenes
