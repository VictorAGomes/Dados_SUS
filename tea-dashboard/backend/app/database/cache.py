import json
import os
from datetime import datetime, timedelta
from typing import Any, Optional

import redis.asyncio as aioredis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

_redis: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis


async def cache_get(key: str) -> Optional[Any]:
    try:
        r = await get_redis()
        val = await r.get(key)
        if val:
            return json.loads(val)
    except Exception:
        pass
    return None


async def cache_set(key: str, value: Any, ttl_seconds: int = 3600):
    try:
        r = await get_redis()
        await r.setex(key, ttl_seconds, json.dumps(value, default=str))
    except Exception:
        pass


async def pg_cache_get(db: AsyncSession, key: str) -> Optional[Any]:
    result = await db.execute(
        text("SELECT data FROM datasus_cache WHERE cache_key = :k AND expires_at > NOW()"),
        {"k": key},
    )
    row = result.fetchone()
    return row[0] if row else None


async def pg_cache_set(db: AsyncSession, key: str, value: Any, ttl_days: int = 30):
    expires_at = datetime.now() + timedelta(days=ttl_days)
    await db.execute(
        text("""
            INSERT INTO datasus_cache (cache_key, data, expires_at)
            VALUES (:k, :v, :e)
            ON CONFLICT (cache_key) DO UPDATE
            SET data = EXCLUDED.data, expires_at = EXCLUDED.expires_at, created_at = NOW()
        """),
        {"k": key, "v": json.dumps(value, default=str), "e": expires_at},
    )
    await db.commit()
