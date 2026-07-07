"""Create Qdrant collections + seed corpora + upload to MinIO.

Supports two modes:
1. Pre-seeded: loads from data/embeddings/level-NN.json (no Ollama needed)
2. Live embedding: generates corpus, embeds via Ollama, uploads (requires Ollama)

Pre-seeded mode is used automatically when embedding JSON files exist.
"""

import asyncio
import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings
from levels.loader import load_levels
from storage.backend import S3Backend

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams


EMBEDDINGS_DIR = Path(__file__).resolve().parent.parent / "data" / "embeddings"


async def seed_from_json(json_path: Path, storage: S3Backend) -> None:
    """Seed a level from pre-generated embeddings JSON. No Ollama needed."""
    with open(json_path) as f:
        data = json.load(f)

    level_num = data["level"]
    collection = data["collection"]
    prefix = data["storage_prefix"]
    records = data["records"]

    print(f"  Level {level_num}: {data['name']} (pre-seeded, {len(records)} chunks)")

    client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

    if client.collection_exists(collection):
        client.delete_collection(collection)
    client.create_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=data["embed_dim"], distance=Distance.COSINE),
    )

    points = []
    for i, rec in enumerate(records):
        # Upload text to S3
        await storage.put(
            rec["object_key"],
            rec["text"].encode("utf-8"),
            metadata=rec["metadata"],
        )

        # Build Qdrant payload
        payload = {
            "object_key": rec["object_key"],
            "chunk_index": rec["chunk_index"],
            "source": rec["source"],
        }
        for key in ("tenant_id", "department", "type"):
            if key in rec["metadata"]:
                payload[key] = rec["metadata"][key]

        points.append(
            PointStruct(
                id=i,
                vector=rec["vector"],
                payload=payload,
            )
        )

    for i in range(0, len(points), 100):
        batch = points[i : i + 100]
        client.upsert(collection_name=collection, points=batch)

    print(f"    Uploaded {len(points)} chunks to S3 + Qdrant ({collection})")
    client.close()


async def seed_live(level_num: int, level, storage: S3Backend) -> None:
    """Seed a level by generating corpus, embedding via Ollama, and uploading."""
    from pipeline.chunker import ChunkConfig, chunk_text
    from pipeline.embedder import embed_batch
    import importlib

    print(f"  Level {level_num}: {level.meta.name} (live embedding)")

    levels_dir = Path(__file__).resolve().parent.parent / "levels"
    level_dir_name = None
    for d in levels_dir.iterdir():
        if d.name.startswith(f"level_{level_num:02d}_"):
            level_dir_name = d.name
            break

    if level_dir_name is None:
        print(f"    SKIP — no directory found for level {level_num}")
        return

    try:
        seed_module = importlib.import_module(f"levels.{level_dir_name}.corpus.seed")
        corpus = seed_module.generate_corpus()
    except (ImportError, AttributeError) as e:
        print(f"    SKIP — no corpus seed: {e}")
        return

    print(f"    Generated {len(corpus)} documents")

    config = level.get_pipeline_config(
        qdrant_url=settings.qdrant_url,
        qdrant_api_key=settings.qdrant_api_key,
        storage=storage,
    )

    all_chunks = []
    for doc in corpus:
        chunks = chunk_text(
            doc["text"],
            ChunkConfig(chunk_size=config.chunk_size, chunk_overlap=config.chunk_overlap),
            metadata=doc.get("metadata", {}),
        )
        all_chunks.extend(chunks)

    print(f"    Chunked into {len(all_chunks)} chunks")

    texts = [c.text for c in all_chunks]
    print(f"    Embedding {len(texts)} chunks...")
    all_vectors = []
    for i in range(0, len(texts), 50):
        batch = texts[i : i + 50]
        vectors = await embed_batch(batch)
        all_vectors.extend(vectors)
        print(f"      Embedded {min(i + 50, len(texts))}/{len(texts)}")

    client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

    if client.collection_exists(config.collection):
        client.delete_collection(config.collection)
    client.create_collection(
        collection_name=config.collection,
        vectors_config=VectorParams(size=settings.embed_dim, distance=Distance.COSINE),
    )

    points = []
    for i, (chunk, vector) in enumerate(zip(all_chunks, all_vectors)):
        object_key = f"{config.storage_prefix}/chunk-{uuid.uuid4().hex[:12]}"

        await storage.put(
            object_key,
            chunk.text.encode("utf-8"),
            metadata=chunk.metadata,
        )

        payload = {
            "object_key": object_key,
            "chunk_index": chunk.index,
            "source": chunk.metadata.get("source", ""),
        }
        for key in ("tenant_id", "department", "type"):
            if key in chunk.metadata:
                payload[key] = chunk.metadata[key]

        points.append(
            PointStruct(
                id=i,
                vector=vector,
                payload=payload,
            )
        )

    for i in range(0, len(points), 100):
        batch = points[i : i + 100]
        client.upsert(collection_name=config.collection, points=batch)

    print(f"    Uploaded {len(points)} chunks to S3 + Qdrant ({config.collection})")
    client.close()


async def main():
    print("DirtyRAG — Initializing collections and corpora\n")

    storage = S3Backend(
        endpoint_url=settings.s3_endpoint_url or None,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        bucket=settings.s3_bucket,
        region=settings.s3_region,
    )

    await storage._ensure_bucket()
    print(f"S3 bucket '{settings.s3_bucket}' ready")

    levels = load_levels()
    if not levels:
        print("No levels found! Check levels/ directory.")
        return

    # Check for pre-seeded embeddings
    has_preseeded = EMBEDDINGS_DIR.exists() and any(EMBEDDINGS_DIR.glob("level-*.json"))
    if has_preseeded:
        print(f"Found pre-seeded embeddings in {EMBEDDINGS_DIR}/")
        print("Using pre-seeded mode (no Ollama needed)\n")
    else:
        print("No pre-seeded embeddings found — using live embedding via Ollama\n")

    for num in sorted(levels.keys()):
        json_path = EMBEDDINGS_DIR / f"level-{num:02d}.json"
        if has_preseeded and json_path.exists():
            await seed_from_json(json_path, storage)
        else:
            await seed_live(num, levels[num], storage)
        print()

    print("Complete. All collections seeded.")

    if settings.ctfd_mode == "ctfd":
        print()
        print("CTFd mode is enabled. If this is a fresh deployment, seed CTFd challenges:")
        print("  python ctfd-plugin/seed_challenges.py --url YOUR_CTFD_URL --token YOUR_ADMIN_TOKEN")
        print("  See CTF-GUIDE.md for details.")


if __name__ == "__main__":
    asyncio.run(main())
