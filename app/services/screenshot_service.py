from __future__ import annotations

import asyncio
import uuid
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from app.core.config import settings
from app.services.oss_service import OSSService


class ScreenshotService:
    """
    网页截图服务。
    """

    def __init__(self) -> None:
        self.oss_service = OSSService()

    async def generate_and_upload_screenshot(self, web_url: str) -> str | None:
        """
        生成截图并上传到 OSS。
        """

        local_file = await asyncio.to_thread(self._save_web_page_screenshot, web_url)
        if local_file is None:
            return None

        date_prefix = datetime.now().strftime("%Y/%m/%d")
        object_key = f"screenshots/{date_prefix}/{uuid.uuid4().hex[:8]}_compressed.png"
        try:
            return await asyncio.to_thread(self.oss_service.upload_file, object_key, local_file)
        except Exception:
            return None
        finally:
            Path(local_file).unlink(missing_ok=True)

    def _save_web_page_screenshot(self, web_url: str) -> str | None:
        """同步截图逻辑。"""

        screenshot_dir = Path(settings.screenshot_root_dir) / uuid.uuid4().hex[:8]
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = screenshot_dir / f"{uuid.uuid4().hex[:8]}.png"

        options = Options()
        if settings.selenium_headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(
            f"--window-size={settings.selenium_window_width},{settings.selenium_window_height}"
        )

        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=options,
        )
        try:
            driver.set_page_load_timeout(settings.selenium_page_load_timeout_seconds)
            driver.implicitly_wait(settings.selenium_implicitly_wait_seconds)
            driver.get(web_url)
            WebDriverWait(driver, settings.selenium_page_load_timeout_seconds).until(
                lambda current_driver: current_driver.execute_script("return document.readyState") == "complete"
            )
            driver.save_screenshot(str(screenshot_path))
            return str(screenshot_path)
        finally:
            driver.quit()

