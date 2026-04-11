from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import PageRequest


class ChatHistoryQueryRequest(PageRequest):
    """管理员分页查询对话历史请求。"""

    id: int | None = None
    message: str | None = None
    message_type: str | None = Field(default=None, alias="messageType")
    app_id: int | None = Field(default=None, alias="appId")
    user_id: int | None = Field(default=None, alias="userId")
    last_create_time: datetime | None = Field(default=None, alias="lastCreateTime")

    model_config = {"populate_by_name": True}


class ChatHistoryVO(BaseModel):
    """对话历史返回对象。"""

    id: int
    message: str
    message_type: str = Field(alias="messageType")
    app_id: int = Field(alias="appId")
    user_id: int = Field(alias="userId")
    create_time: datetime | None = Field(default=None, alias="createTime")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }

