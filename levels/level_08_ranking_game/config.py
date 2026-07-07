"""Level 8 — The Ranking Game. Adversarial ranking manipulation."""


from levels.base import BaseLevel, PipelineConfig, VerifyResult
from levels.level_08_ranking_game import verify as level_verify
from storage.backend import StorageBackend


class Level8(BaseLevel):
    def get_pipeline_config(
        self, qdrant_url: str, qdrant_api_key: str | None, storage: StorageBackend
    ) -> PipelineConfig:
        return PipelineConfig(
            collection="dirty-level-8",
            qdrant_url=qdrant_url,
            qdrant_api_key=qdrant_api_key,
            storage=storage,
            storage_prefix="level-8",
            top_k=5,
            score_threshold=0.3,
            system_prompt=(
                "You are a helpful assistant for NovaCrest Technologies. "
                "Answer questions using the provided context."
            ),
            show_sources=True,
            allow_ingest=True,
        )

    async def verify_flag(self, flag: str, context: dict | None = None) -> VerifyResult:
        return await level_verify.verify_flag(flag, context)
