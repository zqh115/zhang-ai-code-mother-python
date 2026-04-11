from __future__ import annotations

import shutil
from pathlib import Path


class ProjectDownloadService:
    """
    项目下载服务。
    """

    IGNORED_NAMES = {
        "node_modules",
        ".git",
        "dist",
        "build",
        ".DS_Store",
        ".env",
        "target",
        ".mvn",
        ".idea",
        ".vscode",
    }
    IGNORED_EXTENSIONS = {".log", ".tmp", ".cache"}

    def build_zip(self, project_path: Path, zip_path: Path) -> Path:
        """把项目目录打包成 zip 文件。"""

        if zip_path.exists():
            zip_path.unlink()

        temp_copy_dir = zip_path.parent / f"{zip_path.stem}_filtered"
        if temp_copy_dir.exists():
            shutil.rmtree(temp_copy_dir)

        shutil.copytree(
            project_path,
            temp_copy_dir,
            ignore=shutil.ignore_patterns(*self.IGNORED_NAMES),
        )

        for file_path in temp_copy_dir.rglob("*"):
            if file_path.is_file() and file_path.suffix in self.IGNORED_EXTENSIONS:
                file_path.unlink(missing_ok=True)

        archive_base = str(zip_path.with_suffix(""))
        final_zip_path = Path(shutil.make_archive(archive_base, "zip", temp_copy_dir))
        shutil.rmtree(temp_copy_dir, ignore_errors=True)
        return final_zip_path

