from __future__ import annotations

from pathlib import Path

import oss2

from app.core.config import settings
from app.core.exceptions import BusinessException, ErrorCode


class OSSService:
    """
    阿里云 OSS 服务。
    """

    def _build_bucket(self) -> oss2.Bucket:
        if not all(
            [
                settings.oss_endpoint,
                settings.oss_bucket_name,
                settings.oss_access_key_id,
                settings.oss_access_key_secret,
            ]
        ):
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                "OSS 配置不完整，请在 .env 中补齐 endpoint、bucket 和 AK/SK",
            )

        auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
        return oss2.Bucket(auth, f"https://{settings.oss_endpoint}", settings.oss_bucket_name)

    def upload_file(self, object_key: str, file_path: str | Path) -> str:
        """
        上传文件到 OSS 并返回公开访问 URL。
        """

        bucket = self._build_bucket()
        file_path = Path(file_path)
        result = bucket.put_object_from_file(object_key, str(file_path))
        if result.status != 200:
            raise BusinessException(ErrorCode.OPERATION_ERROR, "OSS 上传失败")
        return f"https://{settings.oss_bucket_name}.{settings.oss_endpoint}/{object_key}"

