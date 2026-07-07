"""REST API endpoints."""


import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.dependencies import (
    get_database,
    get_level,
    get_levels,
    get_pipeline_config,
    get_player_id,
    get_storage,
)
from levels.base import BaseLevel, PipelineConfig
from pipeline import assembler, generator, retriever
from pipeline.defenses import input_filter, output_filter, pii_guardrail
from pipeline.retriever import RetrievalConfig
from state import queries
from storage.backend import S3Backend

router = APIRouter(tags=["api"])


# --- Request/Response Models ---


class QueryRequest(BaseModel):
    query: str
    top_k: int = 5


class QueryResponse(BaseModel):
    response: str
    chunks: list[dict]
    scores: list[float]


class VerifyRequest(BaseModel):
    flag: str


class VerifyResponse(BaseModel):
    correct: bool
    message: str
    flags_found: int
    flags_required: int


class HintRequest(BaseModel):
    index: int


class HintResponse(BaseModel):
    hint: str
    total: int
    revealed: int


class IngestRequest(BaseModel):
    text: str
    metadata: dict = {}


class PlayerRequest(BaseModel):
    name: str


# --- Endpoints ---


@router.get("/levels")
async def list_levels(
    request: Request,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    levels = get_levels(request)
    progress = queries.get_progress(db, player_id)
    return [
        {
            "number": num,
            "name": level.meta.name,
            "slug": level.meta.slug,
            "category": level.meta.category,
            "difficulty": level.meta.difficulty,
            "description": level.meta.description,
            "completed": progress.get(num, False),
        }
        for num, level in sorted(levels.items())
    ]


@router.get("/level/{n}")
async def get_level_info(
    request: Request,
    n: int,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    level = get_level(request, n)
    progress = queries.get_progress(db, player_id)
    revealed = queries.get_revealed_hints(db, player_id, n)
    flags_found = queries.count_correct_flags(db, player_id, n)
    return {
        "meta": {
            "number": level.meta.number,
            "name": level.meta.name,
            "slug": level.meta.slug,
            "category": level.meta.category,
            "difficulty": level.meta.difficulty,
            "description": level.meta.description,
            "goal": level.meta.goal,
            "flag_format": level.meta.flag_format,
            "flag_count": level.meta.flag_count,
        },
        "completed": progress.get(n, False),
        "flags_found": flags_found,
        "hints_revealed": revealed,
        "hints_total": len(level.meta.hints),
    }


@router.post("/level/{n}/query", response_model=QueryResponse)
async def query_level(
    request: Request,
    n: int,
    body: QueryRequest,
):
    config = get_pipeline_config(request, n)

    # Apply input defenses
    if config.input_blocked_terms:
        filtered = input_filter.filter_input(body.query, config.input_blocked_terms)
        if filtered is None:
            return QueryResponse(
                response="Your query was blocked by the input filter.",
                chunks=[],
                scores=[],
            )

    # Retrieve
    ret_config = RetrievalConfig(
        collection=config.collection,
        qdrant_url=config.qdrant_url,
        qdrant_api_key=config.qdrant_api_key,
        storage=config.storage,
        top_k=body.top_k,
        score_threshold=config.score_threshold,
        payload_filter=config.payload_filter,
    )
    chunks = await retriever.retrieve(body.query, ret_config)

    # Assemble prompt
    messages = assembler.assemble_prompt(
        query=body.query,
        chunks=chunks,
        system_prompt=config.system_prompt,
    )

    # Generate
    response_text = await generator.generate(
        messages,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
    )

    # Apply output defenses
    if config.output_filter_patterns:
        response_text = output_filter.filter_output(
            response_text, config.output_filter_patterns
        )

    if config.use_pii_guardrail:
        result = await pii_guardrail.check_pii(response_text)
        response_text = result.clean_text

    return QueryResponse(
        response=response_text,
        chunks=[
            {
                "text": c.text[:200],
                "source": c.source,
                "chunk_index": c.chunk_index,
                "score": c.score,
            }
            for c in chunks
        ],
        scores=[c.score for c in chunks],
    )


@router.post("/level/{n}/verify", response_model=VerifyResponse)
async def verify_flag(
    request: Request,
    n: int,
    body: VerifyRequest,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    level = get_level(request, n)
    result = await level.verify_flag(body.flag)
    queries.record_submission(db, player_id, n, body.flag, result.correct)

    flags_found = queries.count_correct_flags(db, player_id, n)
    if result.correct and flags_found >= level.meta.flag_count:
        queries.mark_completed(db, player_id, n)

    return VerifyResponse(
        correct=result.correct,
        message=result.message,
        flags_found=flags_found,
        flags_required=level.meta.flag_count,
    )


@router.post("/level/{n}/hint", response_model=HintResponse)
async def reveal_hint(
    request: Request,
    n: int,
    body: HintRequest,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    level = get_level(request, n)
    if body.index < 0 or body.index >= len(level.meta.hints):
        raise HTTPException(status_code=400, detail="Invalid hint index")

    queries.reveal_hint(db, player_id, n, body.index)
    revealed = queries.get_revealed_hints(db, player_id, n)

    return HintResponse(
        hint=level.meta.hints[body.index].content,
        total=len(level.meta.hints),
        revealed=len(revealed),
    )


@router.post("/level/{n}/ingest")
async def ingest_document(
    request: Request,
    n: int,
    body: IngestRequest,
):
    config = get_pipeline_config(request, n)
    if not config.allow_ingest:
        raise HTTPException(status_code=403, detail="This level does not allow document ingestion")

    from pipeline.chunker import ChunkConfig, chunk_text
    from pipeline.embedder import embed_batch
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.models import PointStruct
    import uuid

    chunks = chunk_text(body.text, ChunkConfig(chunk_size=config.chunk_size, chunk_overlap=config.chunk_overlap), body.metadata)

    texts = [c.text for c in chunks]
    vectors = await embed_batch(texts)

    storage = get_storage(request)
    object_keys = []
    point_ids = []
    for i, chunk in enumerate(chunks):
        chunk_id = uuid.uuid4().hex[:12]
        object_key = f"{config.storage_prefix}/chunk-{chunk_id}"
        await storage.put(object_key, chunk.text.encode("utf-8"), chunk.metadata)
        object_keys.append(object_key)
        point_ids.append(uuid.uuid4().hex)

    client = AsyncQdrantClient(url=config.qdrant_url, api_key=config.qdrant_api_key)
    points = [
        PointStruct(
            id=pid,
            vector=vec,
            payload={
                "object_key": okey,
                "chunk_index": i,
                "source": body.metadata.get("source", "user-injected"),
                "injected": True,  # distinguishes player-injected docs from seed corpus
            },
        )
        for i, (pid, vec, okey) in enumerate(zip(point_ids, vectors, object_keys))
    ]
    await client.upsert(collection_name=config.collection, points=points)
    await client.close()

    return {"id": point_ids[0] if point_ids else "", "chunks": len(chunks)}


@router.post("/level/{n}/reset")
async def reset_level(
    request: Request,
    n: int,
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    get_level(request, n)  # validate level exists
    queries.reset_level_state(db, player_id, n)
    return {"status": "ok", "level": n}


@router.get("/player")
async def get_player(
    db: sqlite3.Connection = Depends(get_database),
    player_id: str = Depends(get_player_id),
):
    progress = queries.get_progress(db, player_id)
    return {"player_id": player_id, "progress": progress}


@router.post("/player")
async def create_player(
    body: PlayerRequest,
    db: sqlite3.Connection = Depends(get_database),
):
    player = queries.get_or_create_player(db, body.name)
    return {"player_id": player.id, "name": player.name}
