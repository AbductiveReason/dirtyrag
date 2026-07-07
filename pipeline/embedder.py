"""Async embedding via Ollama /api/embed endpoint."""


import httpx

from app.config import settings

_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=30.0)
    return _client


async def embed(text: str, prefix: str = "search_query") -> list[float]:
    """Embed a single text. nomic-embed-text uses task prefixes to distinguish
    query embeddings from document embeddings during retrieval."""
    prefixed = f"{prefix}: {text}"
    client = _get_client()
    resp = await client.post(
        f"{settings.ollama_url}/api/embed",
        json={"model": settings.embed_model, "input": prefixed},
    )
    resp.raise_for_status()
    return resp.json()["embeddings"][0]


async def embed_batch(
    texts: list[str], prefix: str = "search_document"
) -> list[list[float]]:
    """Embed multiple texts. Ollama supports batch input."""
    prefixed = [f"{prefix}: {t}" for t in texts]
    client = _get_client()
    resp = await client.post(
        f"{settings.ollama_url}/api/embed",
        json={"model": settings.embed_model, "input": prefixed},
    )
    resp.raise_for_status()
    return resp.json()["embeddings"]
