from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import FileResponse, StreamingResponse
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.core.config import settings
from app.core.database import get_db_session
from app.core.exceptions import ErrorCode, raise_if
from app.core.rate_limit import check_rate_limit
from app.core.redis import get_redis
from app.core.response import page_response, success_response
from app.models.user import User
from app.schemas.app import (
    AppAddRequest,
    AppAdminUpdateRequest,
    AppDeployRequest,
    AppQueryRequest,
    AppUpdateRequest,
)
from app.schemas.common import DeleteRequest
from app.services.app_service import AppService
from app.services.download_service import ProjectDownloadService

router = APIRouter(prefix="/app", tags=["应用"])


@router.post("/add", summary="创建应用")
async def add_app(
    request: AppAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    app_id = await service.create_app(request, current_user)
    return success_response(app_id)


@router.post("/update", summary="更新应用")
async def update_app(
    request: AppUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    result = await service.update_app(request, current_user)
    return success_response(result)


@router.post("/delete", summary="删除应用")
async def delete_app(
    request: DeleteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    result = await service.delete_app(request.id, current_user)
    return success_response(result)


@router.get("/get/vo", summary="根据 ID 获取应用详情")
async def get_app_vo(
    id: int,
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    app_entity = await service.get_by_id(id)
    raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
    return success_response((await service.get_app_vo(app_entity)).model_dump(by_alias=True))


@router.post("/my/list/page/vo", summary="分页获取我的应用")
async def list_my_apps(
    request: AppQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    total, records = await service.list_my_apps_by_page(request, current_user)
    return success_response(
        page_response(
            page_num=request.page_num,
            page_size=request.page_size,
            total_row=total,
            records=[item.model_dump(by_alias=True) for item in records],
        )
    )


@router.post("/good/list/page/vo", summary="分页获取精选应用")
async def list_good_apps(
    request: AppQueryRequest,
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    total, records = await service.list_good_apps_by_page(request)
    return success_response(
        page_response(
            page_num=request.page_num,
            page_size=request.page_size,
            total_row=total,
            records=[item.model_dump(by_alias=True) for item in records],
        )
    )


@router.get("/chat/gen/code", summary="SSE 流式生成代码")
async def chat_to_gen_code(
    app_id: int = Query(alias="appId"),
    message: str = Query(min_length=1),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> StreamingResponse:
    await check_rate_limit(
        redis_client,
        key=f"user:{current_user.id}:chat",
        limit=settings.chat_rate_limit,
        interval_seconds=settings.chat_rate_interval_seconds,
        message="AI 对话请求过于频繁，请稍后再试",
    )

    service = AppService(db, redis_client)

    async def event_stream():
        async for chunk in service.chat_to_gen_code(
            app_id=app_id,
            message=message,
            login_user=current_user,
        ):
            yield f"data: {json.dumps({'d': chunk}, ensure_ascii=False)}\n\n"
        yield "event: done\ndata:\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )


@router.post("/deploy", summary="部署应用")
async def deploy_app(
    request: AppDeployRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    deploy_url = await service.deploy_app(request.app_id, current_user)
    return success_response(deploy_url)


@router.get("/download/{app_id}", summary="下载应用代码")
async def download_app_code(
    app_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> FileResponse:
    service = AppService(db, redis_client)
    app_entity = await service.get_by_id(app_id)
    raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
    raise_if(app_entity.user_id != current_user.id, ErrorCode.NO_AUTH_ERROR, "无权限下载该应用")

    source_dir = service.code_generation_service.get_output_dir(
        app_entity.code_gen_type or "html",
        app_entity.id,
    )
    raise_if(not source_dir.exists(), ErrorCode.NOT_FOUND_ERROR, "应用代码不存在，请先生成代码")

    zip_service = ProjectDownloadService()
    zip_path = Path(settings.temp_root_dir) / f"{app_id}.zip"
    final_zip = zip_service.build_zip(source_dir, zip_path)
    background_tasks.add_task(final_zip.unlink, missing_ok=True)
    return FileResponse(path=final_zip, filename=f"{app_id}.zip", media_type="application/zip")


@router.post("/admin/update", summary="管理员更新应用")
async def admin_update_app(
    request: AppAdminUpdateRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    result = await service.admin_update_app(request)
    return success_response(result)


@router.post("/admin/delete", summary="管理员删除应用")
async def admin_delete_app(
    request: DeleteRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    result = await service.admin_delete_app(request.id)
    return success_response(result)


@router.post("/admin/list/page/vo", summary="管理员分页查询应用")
async def admin_list_apps(
    request: AppQueryRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    total, records = await service.list_apps_by_page(request)
    return success_response(
        page_response(
            page_num=request.page_num,
            page_size=request.page_size,
            total_row=total,
            records=[item.model_dump(by_alias=True) for item in records],
        )
    )


@router.get("/admin/get/vo", summary="管理员根据 ID 获取应用详情")
async def admin_get_app_vo(
    id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    app_entity = await service.get_by_id(id)
    raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
    return success_response((await service.get_app_vo(app_entity)).model_dump(by_alias=True))


@router.get("/memory/{app_id}", summary="调试：查看 Redis 中的 LangChain 记忆")
async def get_app_memory(
    app_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis_client: Redis = Depends(get_redis),
) -> dict:
    service = AppService(db, redis_client)
    app_entity = await service.get_by_id(app_id)
    raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
    raise_if(app_entity.user_id != current_user.id, ErrorCode.NO_AUTH_ERROR, "无权限查看该应用记忆")
    messages = await service.ai_service.get_memory_messages(app_id)
    return success_response(messages)

