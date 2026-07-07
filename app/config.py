from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Qdrant
    qdrant_url: str = "http://localhost:6334"
    qdrant_api_key: str = "dirtyrag-dev-key"
    qdrant_noauth_url: str = "http://localhost:6335"

    # Object Storage (S3-compatible)
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "dirtyrag"
    s3_secret_key: str = "dirtyrag-dev-key"
    s3_bucket: str = "dirtyrag"
    s3_region: str = "us-east-1"

    # Embedding
    ollama_url: str = "http://localhost:11434"
    embed_model: str = "nomic-embed-text:v1.5"
    embed_dim: int = 768

    # LLM
    llm_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen3:30b-a3b"
    llm_api_key: str = ""

    # App
    dirtyrag_db: str = "data/dirtyrag.db"
    dirtyrag_host: str = "0.0.0.0"
    dirtyrag_port: int = 8000
    secret_key: str = "change-me-in-production"

    # Tonic
    tonic_textual_api_key: str = ""

    # CTFd integration: "standalone" = built-in flag form, "ctfd" = redirect to CTFd
    ctfd_mode: str = "standalone"
    ctfd_url: str = ""  # Only used when ctfd_mode=ctfd

    # Source metadata display: "per-level" | "always" | "never"
    show_sources_mode: str = "per-level"

    # Level 7 storage: "minio" = flags in MinIO, "aws" = flags in AWS S3
    level7_storage_mode: str = "minio"
    level7_aws_s3_bucket: str = ""   # Only used when level7_storage_mode=aws
    level7_aws_s3_region: str = ""   # Only used when level7_storage_mode=aws

    # LLM concurrency
    dirtyrag_max_concurrent_llm: int = 1

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
