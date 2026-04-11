from __future__ import annotations

from fastapi import APIRouter

from app.core.response import success_response

router = APIRouter(prefix="/health", tags=["健康检查"])


@router.get("/", summary="健康检查")
async def health() -> dict:
    """
    健康检查接口。
    """

    return success_response("ok")

