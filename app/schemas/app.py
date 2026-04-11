from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import PageRequest
from app.schemas.user import UserVO


class AppAddRequest(BaseModel):
    """创建应用请求。"""

    init_prompt: str = Field(alias="initPrompt", min_length=1)

    model_config = {"populate_by_name": True}


class AppUpdateRequest(BaseModel):
    """普通用户更新应用名称请求。"""

    id: int
    app_name: str = Field(alias="appName", min_length=1)

    model_config = {"populate_by_name": True}


class AppAdminUpdateRequest(BaseModel):
    """管理员更新应用请求。"""

    id: int
    app_name: str | None = Field(default=None, alias="appName")
    cover: str | None = None
    init_prompt: str | None = Field(default=None, alias="initPrompt")
    code_gen_type: str | None = Field(default=None, alias="codeGenType")
    deploy_key: str | None = Field(default=None, alias="deployKey")
    priority: int | None = None

    model_config = {"populate_by_name": True}


class AppDeployRequest(BaseModel):
    """部署应用请求。"""

    app_id: int = Field(alias="appId")

    model_config = {"populate_by_name": True}


class AppQueryRequest(PageRequest):
    """分页查询应用请求。"""

    id: int | None = None
    app_name: str | None = Field(default=None, alias="appName")
    cover: str | None = None
    init_prompt: str | None = Field(default=None, alias="initPrompt")
    code_gen_type: str | None = Field(default=None, alias="codeGenType")
    deploy_key: str | None = Field(default=None, alias="deployKey")
    priority: int | None = None
    user_id: int | None = Field(default=None, alias="userId")

    model_config = {"populate_by_name": True}


class AppVO(BaseModel):
    """应用视图对象。"""

    id: int
    app_name: str | None = Field(alias="appName")
    cover: str | None = None
    init_prompt: str | None = Field(alias="initPrompt")
    code_gen_type: str | None = Field(alias="codeGenType")
    deploy_key: str | None = Field(alias="deployKey")
    deployed_time: datetime | None = Field(default=None, alias="deployedTime")
    priority: int
    user_id: int = Field(alias="userId")
    create_time: datetime | None = Field(default=None, alias="createTime")
    update_time: datetime | None = Field(default=None, alias="updateTime")
    preview_url: str | None = Field(default=None, alias="previewUrl")
    deploy_url: str | None = Field(default=None, alias="deployUrl")
    user: UserVO | None = None

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }

