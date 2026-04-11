from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    """
    用户表 ORM 模型。

    这个类和 Java 里的 `model/entity/User.java` 对应。
    """

    __tablename__ = "user"

    # `Mapped[int]` 是 SQLAlchemy 2.x 的类型注解写法，
    # 它告诉编辑器和 ORM：这个字段映射到数据库列，并且 Python 类型是 int。
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_account: Mapped[str] = mapped_column("userAccount", String(256), unique=True)
    user_password: Mapped[str] = mapped_column("userPassword", String(512))
    user_name: Mapped[str | None] = mapped_column("userName", String(256), default="无名氏")
    user_avatar: Mapped[str | None] = mapped_column("userAvatar", String(1024), nullable=True)
    user_profile: Mapped[str | None] = mapped_column("userProfile", String(512), nullable=True)
    user_role: Mapped[str] = mapped_column("userRole", String(256), default="user")
    edit_time: Mapped[datetime] = mapped_column(
        "editTime",
        DateTime,
        server_default=func.now(),
    )
    create_time: Mapped[datetime] = mapped_column(
        "createTime",
        DateTime,
        server_default=func.now(),
    )
    update_time: Mapped[datetime] = mapped_column(
        "updateTime",
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
    )
    is_delete: Mapped[int] = mapped_column("isDelete", Integer, default=0)

