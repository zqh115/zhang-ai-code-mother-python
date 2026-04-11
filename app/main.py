from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import app_router
from app.core.config import settings
from app.core.database import close_database, init_database
from app.core.exceptions import register_exception_handlers
from app.core.redis import close_redis, init_redis


@asynccontextmanager
async def lifespan(_: FastAPI):
    """
    FastAPI 的生命周期函数。

    这里类似 Spring Boot 中的“应用启动钩子 + 关闭钩子”。
    `yield` 前面的代码会在应用启动时执行，
    `yield` 后面的代码会在应用关闭时执行。
    """

    for directory in (
        settings.temp_root_dir,
        settings.code_output_root_dir,
        settings.code_deploy_root_dir,
        settings.screenshot_root_dir,
    ):
        os.makedirs(directory, exist_ok=True)

    await init_database()
    await init_redis()

    try:
        yield
    finally:
        await close_database()
        await close_redis()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Java(Spring Boot) 迁移到 Python(FastAPI) 的 AI 应用生成平台后端。"
        "接口前缀保持为 /api，文档由 FastAPI 自动生成。"
    ),
    openapi_url=f"{settings.api_prefix}/openapi.json",
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(app_router, prefix=settings.api_prefix)

