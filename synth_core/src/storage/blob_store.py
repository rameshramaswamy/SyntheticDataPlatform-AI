import boto3
import json
import asyncio
import gzip
import io
from datetime import datetime
from botocore.exceptions import ClientError
from src.config.settings import settings
from src.utils.telemetry import logger, measure_time

class BlobStore:
    def __init__(self):
        self.client = boto3.client(
            's3',
            endpoint_url=settings.MINIO_ENDPOINT,
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            region_name=settings.MINIO_REGION
        )
        self._ensure_bucket()

    def _ensure_bucket(self):
        try:
            self.client.head_bucket(Bucket=settings.MINIO_BUCKET)
        except ClientError:
            self.client.create_bucket(Bucket=settings.MINIO_BUCKET)

    async def save_bytes_async(self, key: str, data: bytes, content_type: str) -> str:
        """
        OPTIMIZATION: Upload raw bytes (e.g., Parquet/Images) asynchronously.
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._save_bytes_sync, key, data, content_type)

    def _save_bytes_sync(self, key: str, data: bytes, content_type: str) -> str:
        try:
            self.client.put_object(
                Bucket=settings.MINIO_BUCKET,
                Key=key,
                Body=data,
                ContentType=content_type
            )
            return f"{settings.MINIO_BUCKET}/{key}"
        except Exception as e:
            logger.error(f"Byte Upload Failed: {e}")
            raise e