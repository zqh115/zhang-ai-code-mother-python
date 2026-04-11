"""
集中导入所有 ORM 模型，方便 SQLAlchemy 注册 metadata。
"""

from app.models.app_entity import AppEntity
from app.models.chat_history import ChatHistory
from app.models.user import User

__all__ = ["User", "AppEntity", "ChatHistory"]

