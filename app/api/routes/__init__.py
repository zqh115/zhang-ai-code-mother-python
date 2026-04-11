"""
把所有路由集中到一个地方进行汇总。
"""

from fastapi import APIRouter

from app.api.routes.apps import router as app_router_item
from app.api.routes.chat_history import router as chat_history_router
from app.api.routes.health import router as health_router
from app.api.routes.static_files import router as static_router
from app.api.routes.user import router as user_router

app_router = APIRouter()
app_router.include_router(health_router)
app_router.include_router(user_router)
app_router.include_router(app_router_item)
app_router.include_router(chat_history_router)
app_router.include_router(static_router)

