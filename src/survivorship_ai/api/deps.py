"""FastAPI dependency injection — shared resources."""

from __future__ import annotations

import logging
from functools import lru_cache

from survivorship_ai.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def get_llm_client():
    """Get the configured LLM client (OpenAI or Anthropic)."""
    settings = get_settings()

    if settings.llm_provider == "openai":
        from openai import OpenAI

        return OpenAI(api_key=settings.openai_api_key or None)
    elif settings.llm_provider == "anthropic":
        import anthropic

        return anthropic.Anthropic(api_key=settings.anthropic_api_key or None)
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


def generate_plan_text(system_prompt: str, user_prompt: str) -> str:
    """Call the LLM to generate a plan.

    Returns the raw text response.
    """
    settings = get_settings()
    client = get_llm_client()

    if settings.llm_provider == "openai":
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
            max_tokens=2500,
        )
        return response.choices[0].message.content or ""

    elif settings.llm_provider == "anthropic":
        response = client.messages.create(
            model=settings.llm_model,
            max_tokens=16384,
            temperature=0.3,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text_block = next((b for b in response.content if b.type == "text"), None)
        return text_block.text if text_block else ""

    return ""
