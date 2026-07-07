"""SSE streaming for chat responses."""


import json

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.config import settings
from app.dependencies import get_pipeline_config
from pipeline import assembler, generator, retriever
from pipeline.defenses import input_filter
from pipeline.retriever import RetrievalConfig

router = APIRouter(tags=["stream"])


def _should_show_sources(config) -> bool:
    """Check global mode first, then per-level config."""
    mode = settings.show_sources_mode.lower()
    if mode == "always":
        return True
    if mode == "never":
        return False
    return config.show_sources  # per-level default


@router.get("/level/{n}/stream")
async def stream_response(request: Request, n: int, query: str):
    """SSE endpoint — yields tokens then chunk metadata."""
    config = get_pipeline_config(request, n)

    async def event_stream():
        # Input defense
        if config.input_blocked_terms:
            filtered = input_filter.filter_input(query, config.input_blocked_terms)
            if filtered is None:
                yield f"data: {json.dumps({'token': 'Your query was blocked by the input filter.', 'done': True})}\n\n"
                return

        # Retrieve
        ret_config = RetrievalConfig(
            collection=config.collection,
            qdrant_url=config.qdrant_url,
            qdrant_api_key=config.qdrant_api_key,
            storage=config.storage,
            top_k=5,
            score_threshold=config.score_threshold,
            payload_filter=config.payload_filter,
        )

        try:
            chunks = await retriever.retrieve(query, ret_config)
        except Exception as e:
            yield f"data: {json.dumps({'token': f'Retrieval error: {e}', 'done': True})}\n\n"
            return

        # Assemble
        messages = assembler.assemble_prompt(
            query=query,
            chunks=chunks,
            system_prompt=config.system_prompt,
        )

        # Stream tokens
        try:
            token_stream = await generator.generate(
                messages,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                stream=True,
            )
            async for token in token_stream:
                yield f"data: {json.dumps({'token': token, 'done': False})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'token': f'Generation error: {e}', 'done': True})}\n\n"
            return

        # Send chunk metadata if show_sources is enabled
        sources = None
        if _should_show_sources(config) and chunks:
            sources = [
                {
                    "source": c.source,
                    "chunk_index": c.chunk_index,
                    "score": round(c.score, 3),
                }
                for c in chunks
            ]

        yield f"data: {json.dumps({'token': '', 'done': True, 'sources': sources})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
