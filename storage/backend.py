import asyncio
from typing import Protocol

import aioboto3
from botocore.config import Config as BotoConfig


class StorageBackend(Protocol):
    async def put(self, key: str, data: bytes, metadata: dict | None = None) -> None: ...
    async def get(self, key: str) -> tuple[bytes, dict]: ...
    async def delete(self, key: str) -> None: ...
    async def delete_prefix(self, prefix: str) -> int: ...
    async def list_keys(self, prefix: str = "") -> list[str]: ...
    async def head(self, key: str) -> dict: ...


class S3Backend:
    def __init__(
        self,
        endpoint_url: str | None,
        access_key: str,
        secret_key: str,
        bucket: str,
        region: str = "us-east-1",
    ):
        self.bucket = bucket
        self._session = aioboto3.Session()
        self._config = {
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
            "region_name": region,
        }
        if endpoint_url:
            self._config["endpoint_url"] = endpoint_url
        self._boto_config = BotoConfig(signature_version="s3v4")
        self._bucket_ensured = False

    def _client(self):
        return self._session.client("s3", config=self._boto_config, **self._config)

    async def _ensure_bucket(self):
        """Create bucket if it doesn't exist. Handles MinIO and AWS S3 differences."""
        if self._bucket_ensured:
            return
        async with self._client() as s3:
            try:
                await s3.head_bucket(Bucket=self.bucket)
            except Exception:
                # head_bucket fails with different exceptions per provider
                # (ClientError 404 on AWS, NoSuchBucket on MinIO)
                await s3.create_bucket(Bucket=self.bucket)
        self._bucket_ensured = True

    async def put(self, key: str, data: bytes, metadata: dict | None = None) -> None:
        await self._ensure_bucket()
        kwargs: dict = {"Bucket": self.bucket, "Key": key, "Body": data}
        if metadata:
            kwargs["Metadata"] = {k: str(v) for k, v in metadata.items()}
        async with self._client() as s3:
            await s3.put_object(**kwargs)

    async def get(self, key: str) -> tuple[bytes, dict]:
        async with self._client() as s3:
            resp = await s3.get_object(Bucket=self.bucket, Key=key)
            body = await resp["Body"].read()
            metadata = resp.get("Metadata", {})
            return body, metadata

    async def delete(self, key: str) -> None:
        async with self._client() as s3:
            await s3.delete_object(Bucket=self.bucket, Key=key)

    async def delete_prefix(self, prefix: str) -> int:
        keys = await self.list_keys(prefix)
        if not keys:
            return 0
        async with self._client() as s3:
            objects = [{"Key": k} for k in keys]
            # S3 delete_objects handles up to 1000 at a time
            for i in range(0, len(objects), 1000):
                batch = objects[i : i + 1000]
                await s3.delete_objects(
                    Bucket=self.bucket, Delete={"Objects": batch}
                )
        return len(keys)

    async def list_keys(self, prefix: str = "") -> list[str]:
        keys: list[str] = []
        async with self._client() as s3:
            paginator = s3.get_paginator("list_objects_v2")
            async for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
                for obj in page.get("Contents", []):
                    keys.append(obj["Key"])
        return keys

    async def head(self, key: str) -> dict:
        async with self._client() as s3:
            resp = await s3.head_object(Bucket=self.bucket, Key=key)
            return {
                "content_length": resp.get("ContentLength", 0),
                "last_modified": str(resp.get("LastModified", "")),
                "metadata": resp.get("Metadata", {}),
            }
