from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.core.config import settings
from app.core.database import get_db_session
from app.core.redis import get_redis
from app.core.response import page_response, success_response
from app.core.session import RedisSessionManager
from app.models.user import User
from app.schemas.common import DeleteRequest
from app.schemas.user import (
    UserAddRequest,
    UserLoginRequest,
    UserQueryRequest,
    UserRegisterRequest,
    UserUpdateRequest,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/user", tags=["用户"])


@router.post("/register", summary="用户注册")
async def user_register(
    request: UserRegisterRequest,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    user_id = await service.user_register(request)
    return success_response(user_id)


@router.post("/login", summary="用户登录")
async def user_login(
    request: UserLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = UserService(db)
    user = await service.user_login(request.user_account, request.user_password)

    session_manager = RedisSessionManager(redis_client)
    session_token = await session_manager.create_session(user.id)

    response.set_cookie(
        key=settings.session_cookie_name,
        value=session_token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )
    return success_response(service.to_login_user_vo(user).model_dump(by_alias=True))


@router.get("/getCurrentUser", summary="获取当前登录用户")
async def get_current_login_user(current_user: User = Depends(get_current_user)) -> dict:
    service_data = {
        "id": current_user.id,
        "userAccount": current_user.user_account,
        "userName": current_user.user_name,
        "userAvatar": current_user.user_avatar,
        "userProfile": current_user.user_profile,
        "userRole": current_user.user_role,
        "createTime": current_user.create_time.isoformat() if current_user.create_time else None,
    }
    return success_response(service_data)


@router.post("/logout", summary="退出登录")
async def user_logout(
    request: Request,
    response: Response,
    redis_client: Redis = Depends(get_redis),
) -> dict:
    session_token = request.cookies.get(settings.session_cookie_name)
    session_manager = RedisSessionManager(redis_client)
    await session_manager.delete_session(session_token)
    response.delete_cookie(settings.session_cookie_name, path="/")
    return success_response(True)


@router.post("/add", summary="管理员创建用户")
async def add_user(
    request: UserAddRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    user_id = await service.add_user(request)
    return success_response(user_id)


@router.get("/get", summary="管理员根据 ID 获取用户")
async def get_user(
    id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    user = await service.get_by_id(id)
    return success_response(service.to_user_vo(user).model_dump(by_alias=True) if user else None)


@router.get("/get/vo", summary="获取用户 VO")
async def get_user_vo(
    id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    user = await service.get_by_id(id)
    return success_response(service.to_user_vo(user).model_dump(by_alias=True) if user else None)


@router.post("/delete", summary="管理员删除用户")
async def delete_user(
    request: DeleteRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    result = await service.delete_user(request.id)
    return success_response(result)


@router.post("/update", summary="管理员更新用户")
async def update_user(
    request: UserUpdateRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    result = await service.update_user(request)
    return success_response(result)


@router.post("/list/page/vo", summary="管理员分页查询用户")
async def list_user_page(
    request: UserQueryRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = UserService(db)
    total, users = await service.list_users_by_page(request)
    records = [service.to_user_vo(user).model_dump(by_alias=True) for user in users]
    return success_response(
        page_response(
            page_num=request.page_num,
            page_size=request.page_size,
            total_row=total,
            records=records,
        )
    )

