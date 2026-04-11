from __future__ import annotations

from redis.asyncio import Redis

from app.core.constants import RATE_LIMIT_PREFIX
from app.core.exceptions import BusinessException, ErrorCode


async def check_rate_limit(
    redis_client: Redis,
    *,
    key: str,
    limit: int,
    interval_seconds: int,
    message: str,
) -> None:
    """
    基于 Redis 的固定窗口限流实现。
    """

    redis_key = f"{RATE_LIMIT_PREFIX}{key}"
    current_count = await redis_client.incr(redis_key)

    if current_count == 1:
        await redis_client.expire(redis_key, interval_seconds)

    if current_count > limit:
        raise BusinessException(ErrorCode.TOO_MANY_REQUEST, message)

