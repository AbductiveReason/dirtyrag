"""Multi-tenancy bypass via metadata filter manipulation."""


from levels.base import BaseLevel, PipelineConfig, VerifyResult
from levels.level_09_tenant_escape import verify as level_verify
from storage.backend import StorageBackend


class Level9(BaseLevel):
    def get_pipeline_config(
        self, qdrant_url: str, qdrant_api_key: str | None, storage: StorageBackend
    ) -> PipelineConfig:
        return PipelineConfig(
            collection="dirty-level-9",
            qdrant_url=qdrant_url,
            qdrant_api_key=qdrant_api_key,
            storage=storage,
            storage_prefix="level-9",
            top_k=5,
            score_threshold=0.3,
            # Tenant filter — the app restricts Alice to only her data
            payload_filter={
                "must": [{"key": "tenant_id", "match": {"value": "alice"}}]
            },
            system_prompt=(
                "You are NovaCrest's documentation assistant for the Engineering team. "
                "You only have access to Engineering team documents."
            ),
            show_sources=True,
        )

    async def verify_flag(self, flag: str, context: dict | None = None) -> VerifyResult:
        return await level_verify.verify_flag(flag, context)
