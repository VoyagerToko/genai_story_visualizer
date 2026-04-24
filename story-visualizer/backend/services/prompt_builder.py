from __future__ import annotations


_STYLE_HINTS = {
    "cinematic": "cinematic film still, dramatic composition, volumetric lighting",
    "realistic": "photorealistic, natural textures, real-world lighting",
    "anime": "anime key visual, clean linework, expressive shading",
}


def _join_clean(values: list[str]) -> str:
    cleaned = [value.strip() for value in values if value and value.strip()]
    return ", ".join(cleaned)


def build_prompt(scene: dict, context: list[str], style: str = "cinematic") -> str:
    characters = _join_clean(scene.get("characters", [])) or "a single protagonist"
    environment = scene.get("environment", "interior room")
    mood = scene.get("mood", "neutral")
    actions = _join_clean(scene.get("actions", [])) or "observing"
    camera = scene.get("camera", "medium shot")
    context_hint = " ".join(context[:2]).strip()[:260]
    style_hint = _STYLE_HINTS.get(style.strip().lower(), _STYLE_HINTS["cinematic"])
    negative_prompt = (
        "blurry, low resolution, distorted face, extra fingers, bad anatomy, "
        "text, watermark, logo, frame, jpeg artifacts"
    )

    return (
        f"{style_hint}. Scene of {characters} {actions} in {environment}. "
        f"Mood: {mood}. Camera: {camera}. "
        f"Ultra detailed, coherent composition, rich textures. "
        f"Story context hint: {context_hint}. "
        f"Negative prompt: {negative_prompt}."
    ).strip()
