"""
项目入口文件。

这个文件保持得非常薄，只负责把真正的 FastAPI 应用对象导出来。
这样做和 Java 里的 `ZhangAiCodeMotherApplication` 有点类似：
启动入口单独放在一个地方，业务代码继续按模块拆分。
"""

from app.main import app

