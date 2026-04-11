from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BusinessException, ErrorCode, raise_if
from app.core.security import get_encrypted_password
from app.models.user import User
from app.schemas.user import (
    LoginUserVO,
    UserAddRequest,
    UserQueryRequest,
    UserRegisterRequest,
    UserVO,
    UserUpdateRequest,
)


class UserService:
    """
    用户服务。

    在职责划分上，它对应 Java 项目的 `UserServiceImpl`。
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def user_register(self, request: UserRegisterRequest) -> int:
        """
        用户注册。

        `async def` 表示这是异步函数。
        当函数内部执行数据库 IO 时，`await` 可以把等待时间让出去，
        不会像同步函数那样一直阻塞当前线程。
        """

        raise_if(
            request.user_password != request.check_password,
            ErrorCode.PARAMS_ERROR,
            "两次输入的密码不一致",
        )

        existing_user = await self.db.execute(
            select(User).where(
                User.user_account == request.user_account,
                User.is_delete == 0,
            )
        )
        raise_if(
            existing_user.scalar_one_or_none() is not None,
            ErrorCode.PARAMS_ERROR,
            "用户已存在",
        )

        user = User(
            user_account=request.user_account,
            user_password=get_encrypted_password(request.user_password),
            user_name="无名氏",
            user_role=settings.default_user_role,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user.id

    async def user_login(self, user_account: str, user_password: str) -> User:
        """验证账号密码并返回数据库中的用户对象。"""

        encrypted_password = get_encrypted_password(user_password)
        result = await self.db.execute(
            select(User).where(
                User.user_account == user_account,
                User.user_password == encrypted_password,
                User.is_delete == 0,
            )
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise BusinessException(ErrorCode.PARAMS_ERROR, "用户不存在或者密码错误")
        return user

    async def get_by_id(self, user_id: int) -> User | None:
        """根据主键查询用户。"""

        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_delete == 0)
        )
        return result.scalar_one_or_none()

    async def add_user(self, request: UserAddRequest) -> int:
        """管理员新增用户，默认密码保持与 Java 版本一致。"""

        existing_user = await self.db.execute(
            select(User).where(
                User.user_account == request.user_account,
                User.is_delete == 0,
            )
        )
        raise_if(
            existing_user.scalar_one_or_none() is not None,
            ErrorCode.PARAMS_ERROR,
            "用户已存在",
        )

        user = User(
            user_account=request.user_account,
            user_password=get_encrypted_password("12345678"),
            user_name=request.user_name or "无名氏",
            user_avatar=request.user_avatar,
            user_profile=request.user_profile,
            user_role=request.user_role,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user.id

    async def update_user(self, request: UserUpdateRequest) -> bool:
        """管理员更新用户。"""

        user = await self.get_by_id(request.id)
        raise_if(user is None, ErrorCode.NOT_FOUND_ERROR, "用户不存在")

        if request.user_name is not None:
            user.user_name = request.user_name
        if request.user_avatar is not None:
            user.user_avatar = request.user_avatar
        if request.user_profile is not None:
            user.user_profile = request.user_profile
        if request.user_role is not None:
            user.user_role = request.user_role

        await self.db.commit()
        return True

    async def delete_user(self, user_id: int) -> bool:
        """
        软删除用户。
        """

        user = await self.get_by_id(user_id)
        raise_if(user is None, ErrorCode.NOT_FOUND_ERROR, "用户不存在")
        user.is_delete = 1
        await self.db.commit()
        return True

    async def list_users_by_page(self, request: UserQueryRequest) -> tuple[int, list[User]]:
        """管理员分页查询用户。"""

        filters = [User.is_delete == 0]
        if request.id is not None:
            filters.append(User.id == request.id)
        if request.user_account:
            filters.append(User.user_account.like(f"%{request.user_account}%"))
        if request.user_name:
            filters.append(User.user_name.like(f"%{request.user_name}%"))
        if request.user_profile:
            filters.append(User.user_profile.like(f"%{request.user_profile}%"))
        if request.user_role:
            filters.append(User.user_role == request.user_role)

        total_result = await self.db.execute(select(func.count()).select_from(User).where(*filters))
        total = int(total_result.scalar_one())

        statement = (
            select(User)
            .where(*filters)
            .offset((request.page_num - 1) * request.page_size)
            .limit(request.page_size)
        )
        result = await self.db.execute(statement)
        return total, list(result.scalars().all())

    @staticmethod
    def to_user_vo(user: User) -> UserVO:
        """把 ORM 对象转换成返回给前端的 VO。"""

        return UserVO.model_validate(user)

    @staticmethod
    def to_login_user_vo(user: User) -> LoginUserVO:
        """登录返回对象，本质上也是脱敏用户信息。"""

        return LoginUserVO.model_validate(user)

