from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from app.core.config import settings
from app.core.constants import (
    CODE_GEN_TYPE_HTML,
    CODE_GEN_TYPE_MULTI_FILE,
    CODE_GEN_TYPE_VUE_PROJECT,
)


class CodeGenerationService:
    """
    代码落盘服务。
    """

    HTML_PATTERN = re.compile(r"```html\s*\n([\s\S]*?)```", re.IGNORECASE)
    CSS_PATTERN = re.compile(r"```css\s*\n([\s\S]*?)```", re.IGNORECASE)
    JS_PATTERN = re.compile(r"```(?:js|javascript)\s*\n([\s\S]*?)```", re.IGNORECASE)
    FILE_BLOCK_PATTERN = re.compile(r"```file:([^\n]+)\n([\s\S]*?)```", re.IGNORECASE)

    def get_output_dir(self, code_gen_type: str, app_id: int) -> Path:
        """生成代码输出目录，例如 `tmp/code_output/html_1`。"""

        return Path(settings.code_output_root_dir) / f"{code_gen_type}_{app_id}"

    def get_deploy_dir(self, deploy_key: str) -> Path:
        """部署目录，例如 `tmp/code_deploy/ABC123`。"""

        return Path(settings.code_deploy_root_dir) / deploy_key

    def save_generated_code(self, *, code_gen_type: str, app_id: int, raw_content: str) -> Path:
        """
        把 AI 返回的完整文本解析并写入磁盘。
        """

        output_dir = self.get_output_dir(code_gen_type, app_id)
        if output_dir.exists():
            shutil.rmtree(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if code_gen_type == CODE_GEN_TYPE_HTML:
            html_content = self._extract_first(self.HTML_PATTERN, raw_content) or raw_content
            (output_dir / "index.html").write_text(html_content.strip(), encoding="utf-8")
            return output_dir

        if code_gen_type == CODE_GEN_TYPE_MULTI_FILE:
            html_content = self._extract_first(self.HTML_PATTERN, raw_content) or "<!doctype html><html><body><h1>未生成 HTML</h1></body></html>"
            css_content = self._extract_first(self.CSS_PATTERN, raw_content) or ""
            js_content = self._extract_first(self.JS_PATTERN, raw_content) or ""
            (output_dir / "index.html").write_text(html_content.strip(), encoding="utf-8")
            (output_dir / "style.css").write_text(css_content.strip(), encoding="utf-8")
            (output_dir / "script.js").write_text(js_content.strip(), encoding="utf-8")
            return output_dir

        if code_gen_type == CODE_GEN_TYPE_VUE_PROJECT:
            file_items = list(self.FILE_BLOCK_PATTERN.findall(raw_content))
            if not file_items:
                file_items = self._extract_files_from_json(raw_content)

            for relative_path, content in file_items:
                safe_relative_path = relative_path.strip().replace("\\", "/")
                target_path = output_dir / safe_relative_path
                target_path.parent.mkdir(parents=True, exist_ok=True)
                target_path.write_text(content.strip(), encoding="utf-8")
            return output_dir

        raise ValueError(f"不支持的代码生成类型: {code_gen_type}")

    def resolve_preview_entry(self, code_gen_type: str, app_id: int) -> Path:
        """
        根据生成模式返回预览入口文件。
        """

        output_dir = self.get_output_dir(code_gen_type, app_id)
        dist_index = output_dir / "dist" / "index.html"
        if code_gen_type == CODE_GEN_TYPE_VUE_PROJECT and dist_index.exists():
            return dist_index
        return output_dir / "index.html"

    @staticmethod
    def _extract_first(pattern: re.Pattern[str], content: str) -> str | None:
        """提取第一个匹配到的代码块。"""

        match = pattern.search(content)
        return match.group(1) if match else None

    @staticmethod
    def _extract_files_from_json(content: str) -> list[tuple[str, str]]:
        """
        兼容 JSON 文件清单格式。
        """

        try:
            data = json.loads(content)
            files = data.get("files", [])
            return [(item["path"], item["content"]) for item in files]
        except Exception:
            return []

