from __future__ import annotations

import secrets

from redis.asyncio import Redis

from app.core.constants import LOCK_PREFIX
from app.core.exceptions import BusinessException, ErrorCode


class RedisDistributedLock:
    """
    一个轻量的 Redis 分布式锁实现。
    """

    RELEASE_SCRIPT = """
    if redis.call('get', KEYS[1]) == ARGV[1] then
        return redis.call('del', KEYS[1])
    else
        return 0
    end
    """

    def __init__(
        self,
        redis_client: Redis,
        key: str,
        expire_seconds: int = 30,
        fail_message: str = "请求处理中，请稍后再试",
    ):
        self.redis_client = redis_client
        self.key = f"{LOCK_PREFIX}{key}"
        self.expire_seconds = expire_seconds
        self.fail_message = fail_message
        self.token = secrets.token_hex(16)

    async def acquire(self) -> None:
        """
        尝试获取锁。
        """

        locked = await self.redis_client.set(
            self.key,
            self.token,
            ex=self.expire_seconds,
            nx=True,
        )
        if not locked:
            raise BusinessException(ErrorCode.TOO_MANY_REQUEST, self.fail_message)

    async def release(self) -> None:
        """只释放“属于自己”的锁。"""

        await self.redis_client.eval(self.RELEASE_SCRIPT, 1, self.key, self.token)

    async def __aenter__(self) -> "RedisDistributedLock":
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.release()

