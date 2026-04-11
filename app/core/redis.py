from __future__ import annotations

from collections.abc import AsyncGenerator

from redis.asyncio import Redis
from redis.asyncio import from_url as redis_from_url

from app.core.config import settings

redis_client: Redis | None = None


async def init_redis() -> None:
    """初始化全局 Redis 客户端。"""

    global redis_client
    if redis_client is None:
        redis_client = redis_from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    await redis_client.ping()


async def close_redis() -> None:
    """关闭 Redis 客户端连接。"""

    global redis_client
    if redis_client is not None:
        # redis-py 新旧版本在关闭异步连接时可能使用不同的方法名，
        # 因此这里做一个兼容处理。
        close_method = getattr(redis_client, "aclose", None)
        if close_method is not None:
            await close_method()
        else:
            await redis_client.close()
        redis_client = None


async def get_redis() -> AsyncGenerator[Redis, None]:
    """
    FastAPI 依赖注入版本的 Redis 获取函数。
    """

    global redis_client
    if redis_client is None:
        await init_redis()
    assert redis_client is not None
    yield redis_client
