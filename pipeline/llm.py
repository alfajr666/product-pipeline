from __future__ import annotations

import json
import os
from typing import Any, Optional

from openai import OpenAI
from pydantic import BaseModel


def get_client() -> OpenAI:
    """
    Supports:
    - OpenRouter (OPENROUTER_API_KEY)
    - Cloudflare AI Gateway or any OpenAI-compatible (OPENAI_API_KEY + OPENAI_BASE_URL)
    - Local Ollama / LM Studio (set base_url to http://localhost:11434/v1 and dummy key)
    """
    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY") or "sk-local"
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1"

    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        default_headers={
            "HTTP-Referer": "https://github.com/product-pipeline",
            "X-Title": "Product Pipeline Agents",
        },
    )


def chat(
    system: str,
    user: str,
    model: str = "openai/gpt-4o-mini",
    temperature: float = 0.4,
    response_format: Optional[dict] = None,
) -> str:
    client = get_client()
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
    }
    if response_format:
        kwargs["response_format"] = response_format

    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content or ""


def chat_json(
    system: str,
    user: str,
    model: str = "openai/gpt-4o-mini",
    temperature: float = 0.3,
) -> dict[str, Any]:
    raw = chat(
        system=system,
        user=user,
        model=model,
        temperature=temperature,
        response_format={"type": "json_object"},
    )
    return json.loads(raw)
