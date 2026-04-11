from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import MESSAGE_TYPE_AI, MESSAGE_TYPE_USER
from app.core.exceptions import ErrorCode, raise_if
from app.models.app_entity import AppEntity
from app.models.chat_history import ChatHistory
from app.models.user import User
from app.schemas.chat_history import ChatHistoryQueryRequest


class ChatHistoryService:
    """
    对话历史服务。
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_chat_message(
        self,
        *,
        app_id: int,
        message: str,
        message_type: str,
        user_id: int,
    ) -> bool:
        """保存一条用户消息或 AI 消息。"""

        raise_if(
            message_type not in {MESSAGE_TYPE_USER, MESSAGE_TYPE_AI},
            ErrorCode.PARAMS_ERROR,
            "消息类型非法",
        )

        history = ChatHistory(
            app_id=app_id,
            message=message,
            message_type=message_type,
            user_id=user_id,
        )
        self.db.add(history)
        await self.db.commit()
        return True

    async def delete_by_app_id(self, app_id: int) -> bool:
        """软删除某个应用下的全部对话历史。"""

        result = await self.db.execute(
            select(ChatHistory).where(ChatHistory.app_id == app_id, ChatHistory.is_delete == 0)
        )
        histories = list(result.scalars().all())
        for history in histories:
            history.is_delete = 1
        await self.db.commit()
        return True

    async def list_app_chat_history_by_page(
        self,
        *,
        app_id: int,
        page_size: int,
        last_create_time: datetime | None,
        login_user: User,
    ) -> list[ChatHistory]:
        """
        游标分页查询应用聊天记录。
        """

        raise_if(page_size <= 0 or page_size > 50, ErrorCode.PARAMS_ERROR, "页面大小必须在 1-50 之间")

        app_result = await self.db.execute(
            select(AppEntity).where(AppEntity.id == app_id, AppEntity.is_delete == 0)
        )
        app_entity = app_result.scalar_one_or_none()
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
        _ = login_user

        filters = [ChatHistory.app_id == app_id, ChatHistory.is_delete == 0]
        if last_create_time is not None:
            filters.append(ChatHistory.create_time < last_create_time)

        result = await self.db.execute(
            select(ChatHistory)
            .where(*filters)
            .order_by(ChatHistory.create_time.desc())
            .limit(page_size)
        )
        return list(result.scalars().all())

    async def admin_list_by_page(self, request: ChatHistoryQueryRequest) -> tuple[int, list[ChatHistory]]:
        """管理员分页查询全部对话历史。"""

        filters = [ChatHistory.is_delete == 0]
        if request.id is not None:
            filters.append(ChatHistory.id == request.id)
        if request.message:
            filters.append(ChatHistory.message.like(f"%{request.message}%"))
        if request.message_type:
            filters.append(ChatHistory.message_type == request.message_type)
        if request.app_id is not None:
            filters.append(ChatHistory.app_id == request.app_id)
        if request.user_id is not None:
            filters.append(ChatHistory.user_id == request.user_id)
        if request.last_create_time is not None:
            filters.append(ChatHistory.create_time < request.last_create_time)

        total_result = await self.db.execute(
            select(func.count()).select_from(ChatHistory).where(*filters)
        )
        total = int(total_result.scalar_one())

        result = await self.db.execute(
            select(ChatHistory)
            .where(*filters)
            .order_by(ChatHistory.create_time.desc())
            .offset((request.page_num - 1) * request.page_size)
            .limit(request.page_size)
        )
        return total, list(result.scalars().all())

