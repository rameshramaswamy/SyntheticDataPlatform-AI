import redis.asyncio as redis
import json
from synth_api.config.settings import api_settings

class CacheService:
    _redis = None

    @classmethod
    async def get_redis(cls):
        if not cls._redis:
            # Assume REDIS_URL is in settings
            cls._redis = redis.from_url("redis://localhost:6379", decode_responses=True)
        return cls._redis

    @staticmethod
    async def get_job_status(job_id: str):
        r = await CacheService.get_redis()
        return await r.get(f"job:{job_id}")

    @staticmethod
    async def set_job_status(job_id: str, data: dict, ttl: int = 5):
        r = await CacheService.get_redis()
        await r.setex(f"job:{job_id}", ttl, json.dumps(data))