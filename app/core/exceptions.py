from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.response import _normalize_for_frontend


class ErrorCode(Enum):
    """
    统一错误码枚举。
    """

    SUCCESS = (0, "ok")
    PARAMS_ERROR = (40000, "请求参数错误")
    NOT_LOGIN_ERROR = (40100, "未登录")
    NO_AUTH_ERROR = (40101, "无权限")
    NOT_FOUND_ERROR = (40400, "请求数据不存在")
    FORBIDDEN_ERROR = (40300, "禁止访问")
    TOO_MANY_REQUEST = (42900, "请求过于频繁")
    SYSTEM_ERROR = (50000, "系统内部异常")
    OPERATION_ERROR = (50001, "操作失败")

    @property
    def code(self) -> int:
        return self.value[0]

    @property
    def message(self) -> str:
        return self.value[1]


@dataclass
class BusinessException(Exception):
    """
    自定义业务异常。
    """

    error_code: ErrorCode
    message: str | None = None

    def __post_init__(self) -> None:
        final_message = self.message or self.error_code.message
        super().__init__(final_message)

    @property
    def code(self) -> int:
        return self.error_code.code

    @property
    def final_message(self) -> str:
        return self.message or self.error_code.message


def raise_if(condition: bool, error_code: ErrorCode, message: str | None = None) -> None:
    """
    对应 Java 项目里的 `ThrowUtils.throwIf(...)`。
    """

    if condition:
        raise BusinessException(error_code, message)


def register_exception_handlers(app: FastAPI) -> None:
    """
    把异常处理器注册到 FastAPI。
    """

    @app.exception_handler(BusinessException)
    async def handle_business_exception(
        _: Request, exc: BusinessException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=200,
            content={
                "code": exc.code,
                "data": _normalize_for_frontend(None),
                "message": exc.final_message,
            },
        )

    @app.exception_handler(Exception)
    async def handle_unknown_exception(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "code": ErrorCode.SYSTEM_ERROR.code,
                "data": _normalize_for_frontend(None),
                "message": str(exc) or ErrorCode.SYSTEM_ERROR.message,
            },
        )
