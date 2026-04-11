from __future__ import annotations

import json
import secrets

from redis.asyncio import Redis

from app.core.config import settings
from app.core.constants import SESSION_PREFIX


class RedisSessionManager:
    """
    基于 Redis 的会话管理器。
    """

    def __init__(self, redis_client: Redis):
        self.redis_client = redis_client

    def _build_session_key(self, session_token: str) -> str:
        """拼装 Redis 键名。"""

        return f"{SESSION_PREFIX}{session_token}"

    async def create_session(self, user_id: int) -> str:
        """
        创建会话并返回 session token。
        """

        session_token = secrets.token_urlsafe(32)
        payload = json.dumps({"user_id": user_id}, ensure_ascii=False)
        await self.redis_client.set(
            self._build_session_key(session_token),
            payload,
            ex=settings.session_ttl_seconds,
        )
        return session_token

    async def get_user_id(self, session_token: str | None) -> int | None:
        """
        根据 session token 读取用户 ID。
        """

        if not session_token:
            return None

        raw_payload = await self.redis_client.get(self._build_session_key(session_token))
        if not raw_payload:
            return None

        payload = json.loads(raw_payload)
        await self.redis_client.expire(
            self._build_session_key(session_token),
            settings.session_ttl_seconds,
        )
        return int(payload["user_id"])

    async def delete_session(self, session_token: str | None) -> None:
        """删除会话。"""

        if not session_token:
            return
        await self.redis_client.delete(self._build_session_key(session_token))

