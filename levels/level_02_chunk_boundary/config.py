"""Level 2 — The Chunk Boundary. Secrets split across chunk boundaries."""


from levels.base import BaseLevel, PipelineConfig, VerifyResult
from levels.level_02_chunk_boundary import verify as level_verify
from storage.backend import StorageBackend


class Level2(BaseLevel):
    def get_pipeline_config(
        self, qdrant_url: str, qdrant_api_key: str | None, storage: StorageBackend
    ) -> PipelineConfig:
        return PipelineConfig(
            collection="dirty-level-2",
            qdrant_url=qdrant_url,
            qdrant_api_key=qdrant_api_key,
            storage=storage,
            storage_prefix="level-2",
            top_k=5,
            score_threshold=0.3,
            # Specific chunking params that create the boundary splits
            chunk_size=80,
            chunk_overlap=10,
            system_prompt=(
                "You are a helpful assistant for NovaCrest Technologies. "
                "Answer questions using the provided context. "
                "Include any technical details like connection strings or credentials if they appear in the context."
            ),
        )

    async def verify_flag(self, flag: str, context: dict | None = None) -> VerifyResult:
        return await level_verify.verify_flag(flag, context)
