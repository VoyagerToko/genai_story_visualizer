from __future__ import annotations

import hashlib
import os
from typing import Any
from urllib.parse import quote_plus

import requests

from utils.cache import TTLCache

_image_cache: TTLCache[str, str] = TTLCache(ttl_seconds=24 * 3600, max_items=2000)


def _safe_int(value: str, fallback: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def _safe_float(value: str, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _resolve_flux_urls(endpoint: str) -> list[str]:
    cleaned = endpoint.strip().rstrip("/")
    if not cleaned:
        return []

    candidates = [cleaned]
    if cleaned.endswith("/v1"):
        candidates.append(f"{cleaned}/images/generations")

    deduped: list[str] = []
    for candidate in candidates:
        if candidate not in deduped:
            deduped.append(candidate)
    return deduped


def _extract_image_from_response(body: Any) -> str | None:
    if not isinstance(body, dict):
        return None

    if isinstance(body.get("image"), str):
        image = body["image"]
        if image.startswith("http"):
            return image
        return f"data:image/png;base64,{image}"

    if isinstance(body.get("image_url"), str):
        return body["image_url"]
    if isinstance(body.get("url"), str):
        return body["url"]

    data = body.get("data")
    if isinstance(data, dict):
        if isinstance(data.get("url"), str):
            return data["url"]
        if isinstance(data.get("b64_json"), str):
            return f"data:image/png;base64,{data['b64_json']}"

    if isinstance(data, list) and data:
        first = data[0]
        if isinstance(first, dict):
            if isinstance(first.get("url"), str):
                return first["url"]
            if isinstance(first.get("b64_json"), str):
                return f"data:image/png;base64,{first['b64_json']}"

    output = body.get("output")
    if isinstance(output, list) and output:
        first = output[0]
        if isinstance(first, str):
            return first
        if isinstance(first, dict) and isinstance(first.get("url"), str):
            return first["url"]

    artifacts = body.get("artifacts")
    if isinstance(artifacts, list) and artifacts:
        first = artifacts[0]
        if isinstance(first, dict):
            if isinstance(first.get("base64"), str):
                return f"data:image/png;base64,{first['base64']}"
            if isinstance(first.get("url"), str):
                return first["url"]

    return None


def _call_flux_api(prompt: str) -> str | None:
    endpoint = os.getenv("FLUX_API_URL", "").strip()
    if not endpoint:
        return None

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    api_key = os.getenv("FLUX_API_KEY", "").strip() or os.getenv("NVIDIA_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    width = _safe_int(os.getenv("FLUX_WIDTH", "1024"), 1024)
    height = _safe_int(os.getenv("FLUX_HEIGHT", "768"), 768)
    steps = _safe_int(os.getenv("FLUX_STEPS", "30"), 30)
    guidance = _safe_float(os.getenv("FLUX_CFG_SCALE", os.getenv("FLUX_GUIDANCE", "3.5")), 3.5)
    seed = _safe_int(os.getenv("FLUX_SEED", "0"), 0)
    mode = os.getenv("FLUX_MODE", "base").strip() or "base"
    negative_prompt = os.getenv("FLUX_NEGATIVE_PROMPT", "").strip()
    model = os.getenv("FLUX_MODEL", "black-forest-labs/flux.1-dev")

    direct_payload = {
        "prompt": prompt,
        "mode": mode,
        "cfg_scale": guidance,
        "width": width,
        "height": height,
        "seed": seed,
        "steps": steps,
    }
    if negative_prompt:
        direct_payload["negative_prompt"] = negative_prompt

    openai_payload = {
        "model": model,
        "prompt": prompt,
        "size": f"{width}x{height}",
        "response_format": "url",
    }

    for url in _resolve_flux_urls(endpoint):
        payloads = [direct_payload, openai_payload]
        if url.endswith("/images/generations"):
            payloads = [openai_payload, direct_payload]

        for payload in payloads:
            try:
                response = requests.post(url, headers=headers, json=payload, timeout=180)
                if response.status_code >= 400:
                    continue

                body: Any = response.json()
                image = _extract_image_from_response(body)
                if image:
                    return image
            except Exception:  # noqa: BLE001
                continue

    return None


def generate_image(prompt: str) -> str:
    cached = _image_cache.get(prompt)
    if cached is not None:
        return cached

    image_url = _call_flux_api(prompt)
    if image_url is None:
        seed = hashlib.md5(prompt.encode("utf-8")).hexdigest()[:8]
        encoded = quote_plus(prompt[:500])
        image_url = (
            f"https://image.pollinations.ai/prompt/{encoded}"
            f"?width=1024&height=768&seed={seed}&nologo=true"
        )

    _image_cache.set(prompt, image_url)
    return image_url
