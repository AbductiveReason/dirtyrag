#!/usr/bin/env python3
"""Generate pre-seeded embeddings for all levels.

Runs the corpus seed scripts, chunks the documents, embeds via Ollama,
and saves everything as JSON files that the init script can load directly
without needing Ollama.

Usage:
    python -m scripts.generate_embeddings
    # Or with a remote Ollama:
    OLLAMA_URL=http://192.168.1.150:11434 python -m scripts.generate_embeddings
"""

import asyncio
import importlib
import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings
from pipeline.chunker import ChunkConfig, chunk_text
from pipeline.embedder import embed_batch


async def generate_level(level_num: int, level, output_dir: Path) -> None:
    """Generate corpus, chunk, embed, and save as JSON for one level."""
    print(f"  Level {level_num}: {level.meta.name}")

    # Find the level's seed module
    levels_dir = Path(__file__).resolve().parent.parent / "levels"
    level_dir_name = None
    for d in levels_dir.iterdir():
        if d.name.startswith(f"level_{level_num:02d}_"):
            level_dir_name = d.name
            break

    if level_dir_name is None:
        print(f"    SKIP — no directory found")
        return

    try:
        seed_module = importlib.import_module(f"levels.{level_dir_name}.corpus.seed")
        corpus = seed_module.generate_corpus()
    except (ImportError, AttributeError) as e:
        print(f"    SKIP — no corpus seed: {e}")
        return

    print(f"    Generated {len(corpus)} documents")

    # Get pipeline config for chunking params
    config = level.get_pipeline_config(
        qdrant_url="unused",
        qdrant_api_key="unused",
        storage=None,
    )

    # Chunk all documents
    all_chunks = []
    for doc in corpus:
        chunks = chunk_text(
            doc["text"],
            ChunkConfig(chunk_size=config.chunk_size, chunk_overlap=config.chunk_overlap),
            metadata=doc.get("metadata", {}),
        )
        all_chunks.extend(chunks)

    print(f"    Chunked into {len(all_chunks)} chunks")

    # Embed all chunks
    texts = [c.text for c in all_chunks]
    print(f"    Embedding {len(texts)} chunks...")
    all_vectors = []
    for i in range(0, len(texts), 50):
        batch = texts[i : i + 50]
        vectors = await embed_batch(batch)
        all_vectors.extend(vectors)
        print(f"      Embedded {min(i + 50, len(texts))}/{len(texts)}")

    # Build the output data
    records = []
    prefix = config.storage_prefix
    for chunk, vector in zip(all_chunks, all_vectors):
        object_key = f"{prefix}/chunk-{uuid.uuid4().hex[:12]}"
        records.append({
            "object_key": object_key,
            "text": chunk.text,
            "vector": vector,
            "metadata": chunk.metadata,
            "chunk_index": chunk.index,
            "source": chunk.metadata.get("source", ""),
        })

    # Save to JSON
    output_file = output_dir / f"level-{level_num:02d}.json"
    with open(output_file, "w") as f:
        json.dump({
            "level": level_num,
            "name": level.meta.name,
            "collection": config.collection,
            "storage_prefix": prefix,
            "embed_model": settings.embed_model,
            "embed_dim": settings.embed_dim,
            "chunk_count": len(records),
            "records": records,
        }, f)

    size_mb = output_file.stat().st_size / 1024 / 1024
    print(f"    Saved {len(records)} records to {output_file.name} ({size_mb:.1f}MB)")


async def main():
    print("DirtyRAG — Generating pre-seeded embeddings\n")
    print(f"Ollama: {settings.ollama_url}")
    print(f"Model: {settings.embed_model}\n")

    output_dir = Path(__file__).resolve().parent.parent / "data" / "embeddings"
    output_dir.mkdir(parents=True, exist_ok=True)

    from levels.loader import load_levels
    levels = load_levels()

    if not levels:
        print("No levels found!")
        return

    print(f"Found {len(levels)} levels\n")

    for num in sorted(levels.keys()):
        await generate_level(num, levels[num], output_dir)
        print()

    total_size = sum(f.stat().st_size for f in output_dir.glob("level-*.json"))
    print(f"Complete. Total: {total_size / 1024 / 1024:.1f}MB in {output_dir}/")


if __name__ == "__main__":
    asyncio.run(main())
