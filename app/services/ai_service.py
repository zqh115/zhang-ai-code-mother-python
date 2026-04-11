from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from pathlib import Path

from langchain_community.chat_message_histories import RedisChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.core.constants import (
    CODE_GEN_TYPE_HTML,
    CODE_GEN_TYPE_MULTI_FILE,
    CODE_GEN_TYPE_VUE_PROJECT,
)


class AIService:
    """
    负责 LangChain 集成的服务。
    """

    def __init__(self) -> None:
        self.prompt_dir = Path("resources/prompts")

    @staticmethod
    def _build_chat_model(model_name: str, temperature: float | None = None) -> ChatOpenAI:
        """
        创建一个 OpenAI 兼容模型客户端。
        """

        return ChatOpenAI(
            model=model_name,
            temperature=settings.llm_temperature if temperature is None else temperature,
            max_tokens=settings.llm_max_tokens,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout_seconds,
        )

    def _load_prompt_text(self, file_name: str) -> str:
        """从本地 prompt 文件读取系统提示词。"""

        prompt_text = (self.prompt_dir / file_name).read_text(encoding="utf-8")
        # LangChain 默认把 prompt 当作 f-string 模板处理，
        # 所以示例中的 `{ ... }` 必须转义，否则会被误判成变量占位符。
        return prompt_text.replace("{", "{{").replace("}", "}}")

    def build_chat_history(self, app_id: int) -> RedisChatMessageHistory:
        """
        构建 Redis 持久化聊天记录对象。
        """

        return RedisChatMessageHistory(
            session_id=str(app_id),
            url=settings.redis_url,
            key_prefix=settings.langchain_history_key_prefix,
            ttl=settings.chat_memory_ttl_seconds,
        )

    async def route_code_gen_type(self, user_prompt: str) -> str:
        """
        根据初始化需求自动选择代码生成模式。
        """

        if not settings.llm_api_key:
            prompt_text = user_prompt.lower()
            if any(keyword in prompt_text for keyword in ["管理系统", "后台", "路由", "多页面", "vue", "react", "仪表盘"]):
                return CODE_GEN_TYPE_VUE_PROJECT
            if any(keyword in prompt_text for keyword in ["多文件", "多个文件", "css", "javascript", "交互"]):
                return CODE_GEN_TYPE_MULTI_FILE
            return CODE_GEN_TYPE_HTML

        llm = self._build_chat_model(settings.llm_routing_model_name, temperature=0)
        messages = [
            ("system", self._load_prompt_text("codegen-routing-system-prompt.txt")),
            ("human", "{input}"),
        ]
        chain = ChatPromptTemplate.from_messages(messages) | llm | StrOutputParser()
        raw_result = await chain.ainvoke({"input": user_prompt})
        normalized = raw_result.strip().lower()

        if CODE_GEN_TYPE_VUE_PROJECT in normalized:
            return CODE_GEN_TYPE_VUE_PROJECT
        if CODE_GEN_TYPE_MULTI_FILE in normalized:
            return CODE_GEN_TYPE_MULTI_FILE
        return CODE_GEN_TYPE_HTML

    async def stream_code_generation(
        self,
        *,
        app_id: int,
        code_gen_type: str,
        user_message: str,
    ) -> AsyncGenerator[str, None]:
        """
        流式生成代码。
        """

        if not settings.llm_api_key and settings.ai_enable_fallback_template:
            # 即使没有真实 LLM Key，我们也把对话写入 Redis 记忆，
            # 这样“Redis 保存 LangChain 多轮上下文”这条链路仍然能被验证。
            history = self.build_chat_history(app_id)
            chunks = self._stream_fallback_template(code_gen_type, user_message)
            full_content = "".join(chunks)
            await history.aadd_messages(
                [
                    HumanMessage(content=user_message),
                    AIMessage(content=full_content),
                ]
            )
            for chunk in chunks:
                yield chunk
            return

        system_prompt_name = {
            CODE_GEN_TYPE_HTML: "codegen-html-system-prompt.txt",
            CODE_GEN_TYPE_MULTI_FILE: "codegen-multi-file-system-prompt.txt",
            CODE_GEN_TYPE_VUE_PROJECT: "codegen-vue-project-system-prompt.txt",
        }[code_gen_type]

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self._load_prompt_text(system_prompt_name)),
                MessagesPlaceholder(variable_name="history"),
                ("human", "{input}"),
            ]
        )

        llm = self._build_chat_model(settings.llm_model_name)
        chain = prompt | llm | StrOutputParser()

        chain_with_history = RunnableWithMessageHistory(
            chain,
            lambda session_id: self.build_chat_history(int(session_id)),
            input_messages_key="input",
            history_messages_key="history",
        )

        async for chunk in chain_with_history.astream(
            {"input": user_message},
            config={"configurable": {"session_id": str(app_id)}},
        ):
            yield str(chunk)

    async def get_memory_messages(self, app_id: int) -> list[dict[str, str]]:
        """
        读取 Redis 中保存的 LangChain 消息历史。
        """

        history = self.build_chat_history(app_id)
        messages = await history.aget_messages()
        return [
            {
                "type": message.type,
                "content": getattr(message, "content", ""),
            }
            for message in messages[-settings.chat_memory_window :]
        ]

    def _stream_fallback_template(self, code_gen_type: str, user_message: str) -> list[str]:
        """
        本地兜底模板生成器。
        """

        if code_gen_type == CODE_GEN_TYPE_HTML:
            content = f"""```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI 生成页面</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 0; padding: 40px; background: #f7f8fa; }}
    .card {{ max-width: 900px; margin: 0 auto; background: white; padding: 32px; border-radius: 16px; box-shadow: 0 12px 30px rgba(0,0,0,.08); }}
    h1 {{ margin-top: 0; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>AI 生成页面</h1>
    <p>以下是你的需求：</p>
    <pre>{user_message}</pre>
  </div>
</body>
</html>
```"""
        elif code_gen_type == CODE_GEN_TYPE_MULTI_FILE:
            content = f"""```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>多文件页面</title>
  <link rel="stylesheet" href="style.css" />
</head>
<body>
  <main class="container">
    <h1>多文件生成结果</h1>
    <p>{user_message}</p>
    <button id="helloButton">点击体验交互</button>
  </main>
  <script src="script.js"></script>
</body>
</html>
```

```css
body {{ margin: 0; font-family: Arial, sans-serif; background: #eef2ff; }}
.container {{ max-width: 760px; margin: 80px auto; background: white; padding: 32px; border-radius: 20px; }}
button {{ padding: 12px 20px; border: none; border-radius: 10px; background: #2563eb; color: white; cursor: pointer; }}
```

```javascript
document.getElementById('helloButton').addEventListener('click', () => {{
  alert('这是多文件模式的本地兜底模板。');
}});
```"""
        else:
            files = [
                {
                    "path": "package.json",
                    "content": json.dumps(
                        {
                            "name": "generated-vue-project",
                            "private": True,
                            "version": "0.0.1",
                            "type": "module",
                            "scripts": {"dev": "vite", "build": "vite build"},
                            "dependencies": {"vue": "^3.5.0", "vue-router": "^4.5.0"},
                            "devDependencies": {"@vitejs/plugin-vue": "^5.2.0", "vite": "^6.0.0"},
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                },
                {
                    "path": "index.html",
                    "content": "<!doctype html><html lang='zh-CN'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'><title>Vue 项目</title><script type='module' src='/src/main.js'></script></head><body><div id='app'></div></body></html>",
                },
                {
                    "path": "vite.config.js",
                    "content": "import { defineConfig } from 'vite'\\nimport vue from '@vitejs/plugin-vue'\\nexport default defineConfig({ base: './', plugins: [vue()] })",
                },
                {
                    "path": "src/main.js",
                    "content": "import { createApp } from 'vue'\\nimport App from './App.vue'\\ncreateApp(App).mount('#app')",
                },
                {
                    "path": "src/App.vue",
                    "content": f"<template><main style='padding:32px;font-family:Arial'><h1>Vue 项目兜底模板</h1><p>{user_message}</p></main></template>",
                },
            ]
            content = "\n\n".join(
                f"```file:{item['path']}\n{item['content']}\n```" for item in files
            )

        chunk_size = 120
        return [content[index : index + chunk_size] for index in range(0, len(content), chunk_size)]
