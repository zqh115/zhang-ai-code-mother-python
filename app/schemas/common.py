from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PageRequest(BaseModel):
    """
    通用分页请求模型。
    """

    page_num: int = Field(default=1, alias="pageNum", ge=1)
    page_size: int = Field(default=10, alias="pageSize", ge=1, le=100)
    sort_field: str | None = Field(default=None, alias="sortField")
    sort_order: Literal["ascend", "descend"] | None = Field(
        default=None,
        alias="sortOrder",
    )

    model_config = {
        "populate_by_name": True,
    }


class DeleteRequest(BaseModel):
    """删除请求，只携带一个 ID。"""

    id: int

