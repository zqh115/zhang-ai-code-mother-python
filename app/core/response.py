from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from pydantic import BaseModel

# JavaScript 能安全表示的最大整数是 2^53 - 1。
# 原 Java 项目通过 Jackson 把 Long 全部序列化成字符串，
# 这样前端不会因为 Number 精度问题把雪花 ID 弄坏。
JS_SAFE_INTEGER_MAX = 9007199254740991


def _normalize_for_frontend(value: Any) -> Any:
    """
    递归处理返回数据，尽量对齐 Java 版的 Long -> String 行为。

    处理规则：
    1. 超过 JS 安全整数范围的 int 转成字符串
    2. Pydantic 模型先转成 dict 再继续处理
    3. list / tuple / set / dict 递归处理
    4. datetime / date / time 转 ISO 字符串，避免某些响应里出现原生对象
    """

    if isinstance(value, BaseModel):
        return _normalize_for_frontend(value.model_dump(by_alias=True))

    if isinstance(value, dict):
        return {key: _normalize_for_frontend(item) for key, item in value.items()}

    if isinstance(value, (list, tuple, set)):
        return [_normalize_for_frontend(item) for item in value]

    if isinstance(value, bool):
        return value

    if isinstance(value, int):
        if abs(value) > JS_SAFE_INTEGER_MAX:
            return str(value)
        return value

    if isinstance(value, (datetime, date, time)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return str(value)

    return value


def success_response(data: Any = None, message: str = "ok") -> dict[str, Any]:
    """
    构造成功响应。

    这里会先对数据做一次“前端安全化”处理，
    重点是把超大整数 ID 转成字符串，避免前端丢失精度。
    """

    return {
        "code": 0,
        "data": _normalize_for_frontend(data),
        "message": message,
    }


def page_response(
    *,
    page_num: int,
    page_size: int,
    total_row: int,
    records: list[Any],
) -> dict[str, Any]:
    """
    构造分页数据结构。
    """

    return {
        "pageNum": page_num,
        "pageSize": page_size,
        "totalRow": total_row,
        "records": _normalize_for_frontend(records),
    }
