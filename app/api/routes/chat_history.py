from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.core.database import get_db_session
from app.core.response import page_response, success_response
from app.models.user import User
from app.schemas.chat_history import ChatHistoryQueryRequest
from app.services.chat_history_service import ChatHistoryService

router = APIRouter(prefix="/chatHistory", tags=["对话历史"])


@router.get("/app/{app_id}", summary="分页查询某个应用的对话历史")
async def list_app_chat_history(
    app_id: int,
    page_size: int = Query(default=10, alias="pageSize"),
    last_create_time: datetime | None = Query(default=None, alias="lastCreateTime"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = ChatHistoryService(db)
    records = await service.list_app_chat_history_by_page(
        app_id=app_id,
        page_size=page_size,
        last_create_time=last_create_time,
        login_user=current_user,
    )
    return success_response(
        page_response(
            page_num=1,
            page_size=page_size,
            total_row=len(records),
            records=[
                {
                    "id": item.id,
                    "message": item.message,
                    "messageType": item.message_type,
                    "appId": item.app_id,
                    "userId": item.user_id,
                    "createTime": item.create_time.isoformat() if item.create_time else None,
                }
                for item in records
            ],
        )
    )


@router.post("/admin/list/page/vo", summary="管理员分页查询全部对话历史")
async def list_admin_chat_history(
    request: ChatHistoryQueryRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    service = ChatHistoryService(db)
    total, records = await service.admin_list_by_page(request)
    return success_response(
        page_response(
            page_num=request.page_num,
            page_size=request.page_size,
            total_row=total,
            records=[
                {
                    "id": item.id,
                    "message": item.message,
                    "messageType": item.message_type,
                    "appId": item.app_id,
                    "userId": item.user_id,
                    "createTime": item.create_time.isoformat() if item.create_time else None,
                }
                for item in records
            ],
        )
    )

