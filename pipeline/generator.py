"""LLM inference via OpenAI-compatible chat/completions endpoint."""

from typing import AsyncIterator

import httpx

from app.config import settings

_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=120.0)
    return _client


def _headers() -> dict:
    h = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        h["Authorization"] = f"Bearer {settings.llm_api_key}"
    return h


async def generate(
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 1024,
    stream: bool = False,
) -> str | AsyncIterator[str]:
    """Send messages to LLM. Returns full response or async token stream."""
    body = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": stream,
    }

    client = _get_client()
    url = f"{settings.llm_url}/chat/completions"

    if not stream:
        resp = await client.post(url, json=body, headers=_headers())
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    return _stream_tokens(client, url, body)


async def _stream_tokens(
    client: httpx.AsyncClient, url: str, body: dict
) -> AsyncIterator[str]:
    """Yield tokens as they arrive from the LLM."""
    import json

    async with client.stream("POST", url, json=body, headers=_headers()) as resp:
        resp.raise_for_status()
        async for line in resp.aiter_lines():
            if not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload.strip() == "[DONE]":
                break
            try:
                chunk = json.loads(payload)
                delta = chunk["choices"][0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    yield content
            except (json.JSONDecodeError, KeyError, IndexError):
                continue
