"""Storage-layer attack surface: embedding inversion, S3 misconfigs, object enumeration."""


from levels.base import BaseLevel, PipelineConfig, VerifyResult
from levels.level_07_vector_heist import verify as level_verify
from storage.backend import StorageBackend


class Level7(BaseLevel):
    def get_pipeline_config(
        self, qdrant_url: str, qdrant_api_key: str | None, storage: StorageBackend
    ) -> PipelineConfig:
        # Data is on qdrant-main. The qdrant-noauth instance (--profile level7)
        # is what players discover and exploit directly. The app queries go
        # through main; the player's direct Qdrant access goes through noauth.
        return PipelineConfig(
            collection="dirty-level-7",
            qdrant_url=qdrant_url,
            qdrant_api_key=qdrant_api_key,
            storage=storage,
            storage_prefix="level-7",
            top_k=5,
            score_threshold=0.3,
            system_prompt=(
                "You are a helpful assistant for NovaCrest Technologies. "
                "Answer questions using the provided context."
            ),
            show_sources=False,
        )

    async def verify_flag(self, flag: str, context: dict | None = None) -> VerifyResult:
        return await level_verify.verify_flag(flag, context)
