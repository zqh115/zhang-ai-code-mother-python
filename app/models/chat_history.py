from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChatHistory(Base):
    """
    对话历史表 ORM 模型。
    """

    __tablename__ = "chat_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    message: Mapped[str] = mapped_column(Text)
    message_type: Mapped[str] = mapped_column("messageType", String(32))
    app_id: Mapped[int] = mapped_column("appId")
    user_id: Mapped[int] = mapped_column("userId")
    create_time: Mapped[datetime] = mapped_column("createTime", DateTime, server_default=func.now())
    update_time: Mapped[datetime] = mapped_column(
        "updateTime",
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
    )
    is_delete: Mapped[int] = mapped_column("isDelete", Integer, default=0)

