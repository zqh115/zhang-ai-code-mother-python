from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AppEntity(Base):
    """
    应用表 ORM 模型。

    注意这里类名叫 `AppEntity`，是为了避免和 FastAPI 里的 `app`
    或 Python 包名 `app` 产生阅读上的混淆。
    """

    __tablename__ = "app"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    app_name: Mapped[str | None] = mapped_column("appName", String(256), nullable=True)
    cover: Mapped[str | None] = mapped_column(String(512), nullable=True)
    init_prompt: Mapped[str | None] = mapped_column("initPrompt", Text, nullable=True)
    code_gen_type: Mapped[str | None] = mapped_column("codeGenType", String(64), nullable=True)
    deploy_key: Mapped[str | None] = mapped_column("deployKey", String(64), unique=True, nullable=True)
    deployed_time: Mapped[datetime | None] = mapped_column("deployedTime", DateTime, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    user_id: Mapped[int] = mapped_column("userId")
    edit_time: Mapped[datetime] = mapped_column("editTime", DateTime, server_default=func.now())
    create_time: Mapped[datetime] = mapped_column("createTime", DateTime, server_default=func.now())
    update_time: Mapped[datetime] = mapped_column(
        "updateTime",
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
    )
    is_delete: Mapped[int] = mapped_column("isDelete", Integer, default=0)

