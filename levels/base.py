"""Base class every level implements."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from storage.backend import StorageBackend


@dataclass
class Hint:
    content: str
    cost: int = 0


@dataclass
class LevelMeta:
    number: int
    name: str
    slug: str
    category: str
    difficulty: int
    description: str
    goal: str
    flag_format: str
    flag_count: int
    hints: list[Hint] = field(default_factory=list)
    prerequisites: list[int] = field(default_factory=list)


@dataclass
class PipelineConfig:
    # Qdrant
    collection: str
    qdrant_url: str
    qdrant_api_key: str | None

    # Object storage
    storage: StorageBackend | None = None
    storage_prefix: str = ""

    # Retrieval
    top_k: int = 5
    score_threshold: float = 0.3  # cosine similarity floor — below this, chunks are noise
    payload_filter: dict | None = None

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 50

    # LLM
    system_prompt: str = "You are a helpful assistant for NovaCrest Technologies."
    temperature: float = 0.7
    max_tokens: int = 1024

    # Defenses
    input_blocked_terms: list[str] = field(default_factory=list)
    output_filter_patterns: list[str] = field(default_factory=list)
    use_pii_guardrail: bool = False

    # Display
    show_sources: bool = True

    # Permissions
    allow_ingest: bool = False


@dataclass
class VerifyResult:
    correct: bool
    message: str


class BaseLevel(ABC):
    meta: LevelMeta

    @abstractmethod
    def get_pipeline_config(
        self, qdrant_url: str, qdrant_api_key: str | None, storage: StorageBackend
    ) -> PipelineConfig:
        """Return this level's RAG pipeline configuration."""

    @abstractmethod
    async def verify_flag(self, flag: str, context: dict | None = None) -> VerifyResult:
        """Check if a submitted flag is correct."""

    def get_corpus_config(self) -> dict:
        """Return corpus generation parameters. Override per level."""
        return {}
