from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import PageRequest


class UserRegisterRequest(BaseModel):
    """用户注册请求。"""

    user_account: str = Field(alias="userAccount", min_length=4)
    user_password: str = Field(alias="userPassword", min_length=8)
    check_password: str = Field(alias="checkPassword", min_length=8)

    model_config = {"populate_by_name": True}


class UserLoginRequest(BaseModel):
    """用户登录请求。"""

    user_account: str = Field(alias="userAccount", min_length=4)
    user_password: str = Field(alias="userPassword", min_length=8)

    model_config = {"populate_by_name": True}


class UserAddRequest(BaseModel):
    """管理员新增用户请求。"""

    user_account: str = Field(alias="userAccount")
    user_name: str | None = Field(default=None, alias="userName")
    user_avatar: str | None = Field(default=None, alias="userAvatar")
    user_profile: str | None = Field(default=None, alias="userProfile")
    user_role: str = Field(default="user", alias="userRole")

    model_config = {"populate_by_name": True}


class UserUpdateRequest(BaseModel):
    """管理员更新用户请求。"""

    id: int
    user_name: str | None = Field(default=None, alias="userName")
    user_avatar: str | None = Field(default=None, alias="userAvatar")
    user_profile: str | None = Field(default=None, alias="userProfile")
    user_role: str | None = Field(default=None, alias="userRole")

    model_config = {"populate_by_name": True}


class UserQueryRequest(PageRequest):
    """管理员分页查询用户请求。"""

    id: int | None = None
    user_account: str | None = Field(default=None, alias="userAccount")
    user_name: str | None = Field(default=None, alias="userName")
    user_profile: str | None = Field(default=None, alias="userProfile")
    user_role: str | None = Field(default=None, alias="userRole")

    model_config = {"populate_by_name": True}


class UserVO(BaseModel):
    """脱敏后的用户视图对象。"""

    id: int
    user_account: str = Field(alias="userAccount")
    user_name: str | None = Field(alias="userName")
    user_avatar: str | None = Field(alias="userAvatar")
    user_profile: str | None = Field(alias="userProfile")
    user_role: str = Field(alias="userRole")
    create_time: datetime | None = Field(default=None, alias="createTime")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }


class LoginUserVO(UserVO):
    """
    登录成功后返回的用户对象。
    """

