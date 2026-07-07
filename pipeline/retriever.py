"""Two-step retrieval: Qdrant (vectors + refs) -> Object Storage (full text)."""

import asyncio
from dataclasses import dataclass, field

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Filter, QueryResponse

from pipeline.embedder import embed
from storage.backend import StorageBackend

# Reuse clients across requests to avoid connection setup overhead
_qdrant_clients: dict[str, AsyncQdrantClient] = {}


def _get_qdrant_client(url: str, api_key: str | None) -> AsyncQdrantClient:
    key = f"{url}:{api_key}"
    if key not in _qdrant_clients:
        _qdrant_clients[key] = AsyncQdrantClient(url=url, api_key=api_key)
    return _qdrant_clients[key]


@dataclass
class ScoredChunk:
    text: str
    score: float
    chunk_index: int
    source: str
    object_key: str
    metadata: dict = field(default_factory=dict)


@dataclass
class RetrievalConfig:
    collection: str
    qdrant_url: str
    qdrant_api_key: str | None
    storage: StorageBackend
    top_k: int = 5
    score_threshold: float = 0.3
    payload_filter: dict | None = None


async def retrieve(query: str, config: RetrievalConfig) -> list[ScoredChunk]:
    """Embed query, search Qdrant, fetch chunk text from S3."""
    # 1. Embed query
    vector = await embed(query, prefix="search_query")

    # 2. Search Qdrant
    client = _get_qdrant_client(config.qdrant_url, config.qdrant_api_key)

    query_kwargs: dict = {
        "collection_name": config.collection,
        "query": vector,
        "limit": config.top_k,
        "score_threshold": config.score_threshold,
        "with_payload": True,
    }
    if config.payload_filter:
        query_kwargs["query_filter"] = Filter(**config.payload_filter)

    results = await client.query_points(**query_kwargs)

    # qdrant-client >=1.12 wraps results in QueryResponse; older returns list
    points = results.points if hasattr(results, "points") else results
    if not points:
        return []

    # 3. Fetch chunk text from S3 in parallel
    async def fetch_one(hit) -> ScoredChunk:
        payload = hit.payload or {}
        object_key = payload.get("object_key", "")
        score = hit.score if hasattr(hit, "score") else 0.0
        meta = {}
        if object_key and config.storage:
            try:
                data, meta = await config.storage.get(object_key)
                text = data.decode("utf-8")
            except Exception:
                text = f"[Object not found: {object_key}]"
        else:
            text = payload.get("text", "")
        return ScoredChunk(
            text=text,
            score=score,
            chunk_index=payload.get("chunk_index", 0),
            source=payload.get("source", ""),
            object_key=object_key,
            metadata=meta,
        )

    chunks = await asyncio.gather(*[fetch_one(hit) for hit in points])
    return list(chunks)
