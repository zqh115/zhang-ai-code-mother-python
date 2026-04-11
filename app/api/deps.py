from __future__ import annotations

from fastapi import Cookie, Depends
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db_session
from app.core.exceptions import BusinessException, ErrorCode
from app.core.redis import get_redis
from app.core.security import is_admin
from app.core.session import RedisSessionManager
from app.models.user import User


async def get_current_user(
    session_token: str | None = Cookie(default=None, alias=settings.session_cookie_name),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> User:
    """
    获取当前登录用户。

    这里对应 Java 里的 `userService.getLoginUser(request)`。
    """

    session_manager = RedisSessionManager(redis_client)
    user_id = await session_manager.get_user_id(session_token)
    if user_id is None:
        raise BusinessException(ErrorCode.NOT_LOGIN_ERROR)

    result = await db.execute(
        select(User).where(User.id == user_id, User.is_delete == 0)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise BusinessException(ErrorCode.NOT_LOGIN_ERROR, "登录态已失效，请重新登录")
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    要求当前用户必须是管理员。
    """

    if not is_admin(current_user.user_role):
        raise BusinessException(ErrorCode.NO_AUTH_ERROR)
    return current_user

