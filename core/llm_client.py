from __future__ import annotations

from typing import Callable

import httpx

from core.llm_config import LLMConfig

_ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
_ANTHROPIC_VERSION = "2023-06-01"


def make_claude_fn(config: LLMConfig, api_key: str) -> Callable[[str], str]:
    """Return a callable(prompt) -> str that sends a prompt to the configured LLM."""

    def claude_fn(prompt: str) -> str:
        if config.provider == "anthropic":
            url = _ANTHROPIC_URL
            headers = {
                "x-api-key": api_key,
                "anthropic-version": _ANTHROPIC_VERSION,
                "content-type": "application/json",
            }
            payload = {
                "model": config.model,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "messages": [{"role": "user", "content": prompt}],
            }
        else:
            base = config.base_url.rstrip("/")
            url = f"{base}/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "content-type": "application/json",
            }
            payload = {
                "model": config.model,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "messages": [{"role": "user", "content": prompt}],
            }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        if config.provider == "anthropic":
            return data["content"][0]["text"]
        return data["choices"][0]["message"]["content"]

    return claude_fn


def make_multi_turn_fn(
    config: LLMConfig, api_key: str
) -> Callable[[list[dict[str, str]]], str]:
    """Return a callable(messages) -> str for multi-turn conversations."""

    def multi_turn_fn(messages: list[dict[str, str]]) -> str:
        if config.provider == "anthropic":
            url = _ANTHROPIC_URL
            headers = {
                "x-api-key": api_key,
                "anthropic-version": _ANTHROPIC_VERSION,
                "content-type": "application/json",
            }
            payload = {
                "model": config.model,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "messages": messages,
            }
        else:
            base = config.base_url.rstrip("/")
            url = f"{base}/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "content-type": "application/json",
            }
            payload = {
                "model": config.model,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "messages": messages,
            }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        if config.provider == "anthropic":
            return data["content"][0]["text"]
        return data["choices"][0]["message"]["content"]

    return multi_turn_fn
