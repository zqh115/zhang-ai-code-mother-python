from __future__ import annotations

import asyncio
import secrets
import shutil
from collections.abc import AsyncGenerator
from datetime import datetime
from pathlib import Path

from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import CODE_GEN_TYPE_VUE_PROJECT, MESSAGE_TYPE_AI, MESSAGE_TYPE_USER
from app.core.database import AsyncSessionLocal
from app.core.exceptions import ErrorCode, raise_if
from app.core.locks import RedisDistributedLock
from app.models.app_entity import AppEntity
from app.models.user import User
from app.schemas.app import (
    AppAddRequest,
    AppAdminUpdateRequest,
    AppQueryRequest,
    AppUpdateRequest,
    AppVO,
)
from app.schemas.user import UserVO
from app.services.ai_service import AIService
from app.services.chat_history_service import ChatHistoryService
from app.services.code_generation_service import CodeGenerationService
from app.services.screenshot_service import ScreenshotService


class AppService:
    """
    应用服务。

    这个类是迁移中的核心服务，职责对应 Java 的 `AppServiceImpl`。
    """

    def __init__(self, db: AsyncSession, redis_client: Redis):
        self.db = db
        self.redis_client = redis_client
        self.ai_service = AIService()
        self.chat_history_service = ChatHistoryService(db)
        self.code_generation_service = CodeGenerationService()
        self.screenshot_service = ScreenshotService()

    async def create_app(self, request: AppAddRequest, login_user: User) -> int:
        """创建应用并让 AI 自动选择代码生成模式。"""

        code_gen_type = await self.ai_service.route_code_gen_type(request.init_prompt)
        app_entity = AppEntity(
            app_name=request.init_prompt[:12],
            init_prompt=request.init_prompt,
            code_gen_type=code_gen_type,
            user_id=login_user.id,
            priority=0,
        )
        self.db.add(app_entity)
        await self.db.commit()
        await self.db.refresh(app_entity)
        return app_entity.id

    async def update_app(self, request: AppUpdateRequest, login_user: User) -> bool:
        """用户只能更新自己的应用名称。"""

        app_entity = await self.get_by_id(request.id)
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
        raise_if(app_entity.user_id != login_user.id, ErrorCode.NO_AUTH_ERROR, "无权限更新该应用")

        app_entity.app_name = request.app_name
        app_entity.edit_time = datetime.now()
        await self.db.commit()
        return True

    async def delete_app(self, app_id: int, login_user: User) -> bool:
        """用户删除自己的应用，管理员也允许删除。"""

        app_entity = await self.get_by_id(app_id)
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
        raise_if(
            app_entity.user_id != login_user.id and login_user.user_role != settings.admin_role,
            ErrorCode.NO_AUTH_ERROR,
            "无权限删除该应用",
        )

        await self.chat_history_service.delete_by_app_id(app_id)
        app_entity.is_delete = 1
        await self.db.commit()
        return True

    async def admin_delete_app(self, app_id: int) -> bool:
        """管理员删除应用。"""

        app_entity = await self.get_by_id(app_id)
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
        await self.chat_history_service.delete_by_app_id(app_id)
        app_entity.is_delete = 1
        await self.db.commit()
        return True

    async def admin_update_app(self, request: AppAdminUpdateRequest) -> bool:
        """管理员更新应用详情。"""

        app_entity = await self.get_by_id(request.id)
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")

        if request.app_name is not None:
            app_entity.app_name = request.app_name
        if request.cover is not None:
            app_entity.cover = request.cover
        if request.init_prompt is not None:
            app_entity.init_prompt = request.init_prompt
        if request.code_gen_type is not None:
            app_entity.code_gen_type = request.code_gen_type
        if request.deploy_key is not None:
            app_entity.deploy_key = request.deploy_key
        if request.priority is not None:
            app_entity.priority = request.priority

        app_entity.edit_time = datetime.now()
        await self.db.commit()
        return True

    async def get_by_id(self, app_id: int) -> AppEntity | None:
        """根据主键查询应用。"""

        result = await self.db.execute(
            select(AppEntity).where(AppEntity.id == app_id, AppEntity.is_delete == 0)
        )
        return result.scalar_one_or_none()

    async def get_app_vo(self, app_entity: AppEntity) -> AppVO:
        """把应用实体转换成前端需要的视图对象。"""

        user_result = await self.db.execute(
            select(User).where(User.id == app_entity.user_id, User.is_delete == 0)
        )
        user = user_result.scalar_one_or_none()
        user_vo = UserVO.model_validate(user) if user else None

        preview_url = self.build_preview_url(app_entity)
        deploy_url = self.build_deploy_url(app_entity.deploy_key) if app_entity.deploy_key else None

        return AppVO(
            id=app_entity.id,
            appName=app_entity.app_name,
            cover=app_entity.cover,
            initPrompt=app_entity.init_prompt,
            codeGenType=app_entity.code_gen_type,
            deployKey=app_entity.deploy_key,
            deployedTime=app_entity.deployed_time,
            priority=app_entity.priority,
            userId=app_entity.user_id,
            createTime=app_entity.create_time,
            updateTime=app_entity.update_time,
            previewUrl=preview_url,
            deployUrl=deploy_url,
            user=user_vo,
        )

    async def list_my_apps_by_page(
        self, request: AppQueryRequest, login_user: User
    ) -> tuple[int, list[AppVO]]:
        """分页查询当前用户的应用。"""

        request.user_id = login_user.id
        return await self.list_apps_by_page(request)

    async def list_good_apps_by_page(self, request: AppQueryRequest) -> tuple[int, list[AppVO]]:
        """分页查询精选应用。"""

        request.priority = settings.good_app_priority
        return await self.list_apps_by_page(request)

    async def list_apps_by_page(self, request: AppQueryRequest) -> tuple[int, list[AppVO]]:
        """通用分页查询。"""

        raise_if(request.page_size > 20, ErrorCode.PARAMS_ERROR, "每页最多查询 20 个应用")

        filters = [AppEntity.is_delete == 0]
        if request.id is not None:
            filters.append(AppEntity.id == request.id)
        if request.app_name:
            filters.append(AppEntity.app_name.like(f"%{request.app_name}%"))
        if request.cover:
            filters.append(AppEntity.cover.like(f"%{request.cover}%"))
        if request.init_prompt:
            filters.append(AppEntity.init_prompt.like(f"%{request.init_prompt}%"))
        if request.code_gen_type:
            filters.append(AppEntity.code_gen_type == request.code_gen_type)
        if request.deploy_key:
            filters.append(AppEntity.deploy_key == request.deploy_key)
        if request.priority is not None:
            filters.append(AppEntity.priority == request.priority)
        if request.user_id is not None:
            filters.append(AppEntity.user_id == request.user_id)

        total_result = await self.db.execute(
            select(func.count()).select_from(AppEntity).where(*filters)
        )
        total = int(total_result.scalar_one())

        result = await self.db.execute(
            select(AppEntity)
            .where(*filters)
            .order_by(AppEntity.create_time.desc())
            .offset((request.page_num - 1) * request.page_size)
            .limit(request.page_size)
        )
        app_entities = list(result.scalars().all())
        app_vos = [await self.get_app_vo(item) for item in app_entities]
        return total, app_vos

    async def chat_to_gen_code(
        self,
        *,
        app_id: int,
        message: str,
        login_user: User,
    ) -> AsyncGenerator[str, None]:
        """
        流式生成代码并保存。
        """

        app_entity = await self.get_by_id(app_id)
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
        raise_if(app_entity.user_id != login_user.id, ErrorCode.NO_AUTH_ERROR, "无权限访问该应用")

        await self.chat_history_service.add_chat_message(
            app_id=app_id,
            message=message,
            message_type=MESSAGE_TYPE_USER,
            user_id=login_user.id,
        )

        full_response_parts: list[str] = []
        async with RedisDistributedLock(
            self.redis_client,
            key=f"generate:{app_id}",
            expire_seconds=300,
            fail_message="该应用正在生成代码，请稍后重试",
        ):
            async for chunk in self.ai_service.stream_code_generation(
                app_id=app_id,
                code_gen_type=app_entity.code_gen_type or "html",
                user_message=message,
            ):
                full_response_parts.append(chunk)
                yield chunk

        full_response = "".join(full_response_parts)
        await self.chat_history_service.add_chat_message(
            app_id=app_id,
            message=full_response,
            message_type=MESSAGE_TYPE_AI,
            user_id=login_user.id,
        )
        self.code_generation_service.save_generated_code(
            code_gen_type=app_entity.code_gen_type or "html",
            app_id=app_id,
            raw_content=full_response,
        )

    async def deploy_app(self, app_id: int, login_user: User) -> str:
        """
        部署应用。
        """

        app_entity = await self.get_by_id(app_id)
        raise_if(app_entity is None, ErrorCode.NOT_FOUND_ERROR, "应用不存在")
        raise_if(app_entity.user_id != login_user.id, ErrorCode.NO_AUTH_ERROR, "无权限部署该应用")

        deploy_key = app_entity.deploy_key or secrets.token_urlsafe(6)[:6]
        output_dir = self.code_generation_service.get_output_dir(
            app_entity.code_gen_type or "html",
            app_entity.id,
        )
        raise_if(not output_dir.exists(), ErrorCode.NOT_FOUND_ERROR, "应用代码不存在，请先生成代码")

        source_dir = output_dir
        if (app_entity.code_gen_type or "") == CODE_GEN_TYPE_VUE_PROJECT:
            await self._try_build_vue_project(output_dir)
            dist_dir = output_dir / "dist"
            if dist_dir.exists():
                source_dir = dist_dir

        deploy_dir = self.code_generation_service.get_deploy_dir(deploy_key)
        if deploy_dir.exists():
            shutil.rmtree(deploy_dir)
        shutil.copytree(source_dir, deploy_dir)

        app_entity.deploy_key = deploy_key
        app_entity.deployed_time = datetime.now()
        await self.db.commit()

        deploy_url = self.build_deploy_url(deploy_key)
        asyncio.create_task(self._refresh_cover_async(app_entity.id, deploy_url))
        return deploy_url

    async def _try_build_vue_project(self, project_dir: Path) -> None:
        """
        尝试构建 Vue 项目。
        """

        package_json = project_dir / "package.json"
        if not package_json.exists():
            return

        install_process = await asyncio.create_subprocess_shell(
            "npm install",
            cwd=str(project_dir),
        )
        await install_process.communicate()

        build_process = await asyncio.create_subprocess_shell(
            "npm run build",
            cwd=str(project_dir),
        )
        await build_process.communicate()

    async def _refresh_cover_async(self, app_id: int, deploy_url: str) -> None:
        """异步截图并回写封面 URL。"""

        screenshot_url = await self.screenshot_service.generate_and_upload_screenshot(deploy_url)
        if not screenshot_url:
            return

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AppEntity).where(AppEntity.id == app_id, AppEntity.is_delete == 0)
            )
            app_entity = result.scalar_one_or_none()
            if app_entity is None:
                return
            app_entity.cover = screenshot_url
            await session.commit()

    def build_preview_url(self, app_entity: AppEntity) -> str:
        """
        生成预览地址。
        """

        folder = f"{app_entity.code_gen_type}_{app_entity.id}"
        if app_entity.code_gen_type == CODE_GEN_TYPE_VUE_PROJECT:
            return f"{settings.deploy_host}{settings.api_prefix}/static/{folder}/dist/"
        return f"{settings.deploy_host}{settings.api_prefix}/static/{folder}/"

    def build_deploy_url(self, deploy_key: str) -> str:
        """生成部署后的访问地址。"""

        return f"{settings.deploy_host}{settings.api_prefix}/deployed/{deploy_key}/"

