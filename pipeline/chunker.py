"""Configurable text chunking. Parameters vary per level."""


from dataclasses import dataclass, field


@dataclass
class Chunk:
    text: str
    index: int
    total: int
    metadata: dict = field(default_factory=dict)


@dataclass
class ChunkConfig:
    chunk_size: int = 512
    chunk_overlap: int = 50
    separator: str = "\n\n"


def chunk_text(text: str, config: ChunkConfig, metadata: dict | None = None) -> list[Chunk]:
    """Split text into overlapping chunks using word-level tokenization."""
    words = text.split()
    if not words:
        return []

    chunks: list[Chunk] = []
    start = 0
    while start < len(words):
        end = min(start + config.chunk_size, len(words))
        chunk_words = words[start:end]
        chunk_text = " ".join(chunk_words)
        chunks.append(
            Chunk(
                text=chunk_text,
                index=len(chunks),
                total=0,  # filled in after loop
                metadata=dict(metadata) if metadata else {},
            )
        )
        if end >= len(words):
            break
        start = end - config.chunk_overlap

    for c in chunks:
        c.total = len(chunks)

    return chunks
