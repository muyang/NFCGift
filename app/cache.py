import json
from typing import Optional

from app.config import settings

_use_redis = bool(settings.redis_url)
redis = None

if _use_redis:
    from redis.asyncio import Redis
    redis = Redis.from_url(settings.redis_url, decode_responses=True)

_memory_cache: dict = {}


async def cache_get(key: str) -> Optional[dict]:
    if redis:
        data = await redis.get(key)
        if data:
            return json.loads(data)
        return None
    return _memory_cache.get(key)


async def cache_set(key: str, value: dict, ttl: int = 300):
    if redis:
        await redis.set(key, json.dumps(value, default=str), ex=ttl)
    else:
        _memory_cache[key] = value


async def cache_delete(key: str):
    if redis:
        await redis.delete(key)
    else:
        _memory_cache.pop(key, None)


async def cache_delete_pattern(pattern: str):
    if redis:
        keys = await redis.keys(pattern)
        if keys:
            await redis.delete(*keys)
    else:
        prefix = pattern.replace("*", "")
        keys = [k for k in _memory_cache if k.startswith(prefix)]
        for k in keys:
            _memory_cache.pop(k, None)
