from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

from app.core.config import settings

router = APIRouter(tags=["静态资源"])


def _guess_content_type(file_path: Path) -> str:
    """根据扩展名猜测 Content-Type。"""

    if file_path.suffix == ".html":
        return "text/html; charset=utf-8"
    if file_path.suffix == ".css":
        return "text/css; charset=utf-8"
    if file_path.suffix == ".js":
        return "application/javascript; charset=utf-8"
    if file_path.suffix == ".png":
        return "image/png"
    if file_path.suffix in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if file_path.suffix == ".svg":
        return "image/svg+xml"
    return "application/octet-stream"


@router.get("/static/{resource_path:path}", summary="访问生成目录中的静态资源")
async def serve_generated_static(resource_path: str):
    """
    预览生成结果。
    """

    base_dir = Path(settings.code_output_root_dir)
    target_path = (base_dir / resource_path).resolve()

    if not str(target_path).startswith(str(base_dir.resolve())):
        raise HTTPException(status_code=404)

    if target_path.is_dir():
        if not resource_path.endswith("/"):
            return RedirectResponse(url=f"{settings.api_prefix}/static/{resource_path}/")
        target_path = target_path / "index.html"

    if not target_path.exists():
        raise HTTPException(status_code=404)

    return FileResponse(path=target_path, media_type=_guess_content_type(target_path))


@router.get("/deployed/{resource_path:path}", summary="访问部署目录中的静态资源")
async def serve_deployed_static(resource_path: str):
    """访问 `tmp/code_deploy` 下的已部署资源。"""

    base_dir = Path(settings.code_deploy_root_dir)
    target_path = (base_dir / resource_path).resolve()

    if not str(target_path).startswith(str(base_dir.resolve())):
        raise HTTPException(status_code=404)

    if target_path.is_dir():
        if not resource_path.endswith("/"):
            return RedirectResponse(url=f"{settings.api_prefix}/deployed/{resource_path}/")
        target_path = target_path / "index.html"

    if not target_path.exists():
        raise HTTPException(status_code=404)

    return FileResponse(path=target_path, media_type=_guess_content_type(target_path))

