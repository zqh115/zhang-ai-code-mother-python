from __future__ import annotations

import hashlib

from app.core.config import settings


def get_encrypted_password(password: str) -> str:
    """
    对密码做兼容性加密。

    这里故意保留 Java 项目里的“盐值 + MD5”逻辑，
    目的是让迁移后的密码行为与原项目保持一致。
    """

    raw_text = f"{settings.password_salt}{password}"
    return hashlib.md5(raw_text.encode("utf-8")).hexdigest()


def is_admin(user_role: str) -> bool:
    """判断当前角色是否为管理员。"""

    return user_role == settings.admin_role

