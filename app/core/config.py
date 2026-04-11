from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    应用配置类。

    这相当于 Spring Boot 中把 `application.yml`、`application-local.yml`
    里的配置映射到一个 Python 对象。
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "zhang-ai-code-mother-python"
    app_env: Literal["local", "prod"] = "local"
    debug: bool = True
    api_prefix: str = "/api"
    host: str = "0.0.0.0"
    port: int = 8123

    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "root"
    mysql_database: str = "zhang_ai_code_mother"
    mysql_driver: Literal["asyncmy", "aiomysql"] = "asyncmy"
    sql_echo: bool = False
    auto_create_tables: bool = False

    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0
    redis_ttl_seconds: int = 3600
    session_ttl_seconds: int = 60 * 60 * 24 * 30

    session_cookie_name: str = "zhang_ai_session"
    session_cookie_secure: bool = False
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    default_user_role: str = "user"
    admin_role: str = "admin"
    good_app_priority: int = 99
    password_salt: str = "zqh"

    temp_root_dir: str = "tmp"
    code_output_root_dir: str = "tmp/code_output"
    code_deploy_root_dir: str = "tmp/code_deploy"
    screenshot_root_dir: str = "tmp/screenshots"
    deploy_host: str = "http://127.0.0.1:8123"

    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model_name: str = "deepseek-chat"
    llm_reasoning_model_name: str = "deepseek-reasoner"
    llm_routing_model_name: str = "deepseek-chat"
    llm_max_tokens: int = 8192
    llm_temperature: float = 0.2
    llm_timeout_seconds: int = 120
    llm_reasoning_max_tokens: int = 32768
    llm_reasoning_temperature: float = 0.1
    ai_enable_fallback_template: bool = True
    chat_memory_window: int = 20
    chat_memory_ttl_seconds: int = 60 * 60 * 24 * 7
    langchain_history_key_prefix: str = "langchain:history:"

    oss_endpoint: str = ""
    oss_bucket_name: str = ""
    oss_region: str = ""
    oss_access_key_id: str = ""
    oss_access_key_secret: str = ""

    selenium_headless: bool = True
    selenium_window_width: int = 1600
    selenium_window_height: int = 900
    selenium_page_load_timeout_seconds: int = 30
    selenium_implicitly_wait_seconds: int = 10

    chat_rate_limit: int = 5
    chat_rate_interval_seconds: int = 60

    @computed_field  # type: ignore[misc]
    @property
    def database_url(self) -> str:
        """
        计算 SQLAlchemy 使用的数据库连接串。
        """

        return (
            f"mysql+{self.mysql_driver}://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )

    @computed_field  # type: ignore[misc]
    @property
    def redis_url(self) -> str:
        """
        生成 Redis 连接串。
        """

        auth_part = ""
        if self.redis_password:
            auth_part = f":{self.redis_password}@"
        return f"redis://{auth_part}{self.redis_host}:{self.redis_port}/{self.redis_db}"


@lru_cache
def get_settings() -> Settings:
    """
    `lru_cache` 的作用是缓存函数结果。
    """

    return Settings()


settings = get_settings()
