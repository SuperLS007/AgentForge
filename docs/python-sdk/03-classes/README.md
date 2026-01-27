# 03. 类定义

## ClaudeSDKClient

**维护跨多次交换的对话会话**。这是 TypeScript SDK 的 `query()` 函数在 Python 中的等价物 - 它创建一个可以继续对话的客户端对象。

---

### 关键特性

- **会话连续性**: 跨多个 `query()` 调用维护对话上下文
- **同一对话**: Claude 记住会话中的先前消息
- **中断支持**: 可以中途停止 Claude
- **显式生命周期**: 你控制会话何时开始和结束
- **响应驱动流**: 可以响应响应并发送跟进
- **自定义工具与钩子**: 支持自定义工具（使用 `@tool` 装饰器创建）和钩子

---

### 类定义

```python
class ClaudeSDKClient:
    def __init__(self, options: ClaudeAgentOptions | None = None)
    async def connect(self, prompt: str | AsyncIterable[dict] | None = None) -> None
    async def query(self, prompt: str | AsyncIterable[dict], session_id: str = "default") -> None
    async def receive_messages(self) -> AsyncIterator[Message]
    async def receive_response(self) -> AsyncIterator[Message]
    async def interrupt(self) -> None
    async def rewind_files(self, user_message_uuid: str) -> None
    async def disconnect(self) -> None
```

---

### 方法说明

| 方法 | 描述 |
|------|------|
| `__init__(options)` | 使用可选配置初始化客户端 |
| `connect(prompt)` | 使用可选初始提示或消息流连接到 Claude |
| `query(prompt, session_id)` | 以流模式发送新请求 |
| `receive_messages()` | 将来自 Claude 的所有消息接收为异步迭代器 |
| `receive_response()` | 接收消息直到（并包括）ResultMessage |
| `interrupt()` | 发送中断信号（仅在流模式中有效） |
| `rewind_files(user_message_uuid)` | 将文件恢复到指定用户消息时的状态。需要 `enable_file_checkpointing=True` |
| `disconnect()` | 断开与 Claude 的连接 |

---

### 上下文管理器支持

客户端可以用作异步上下文管理器，实现自动连接管理：

```python
async with ClaudeSDKClient() as client:
    await client.query("你好 Claude")
    async for message in client.receive_response():
        print(message)
```

> **重要**：迭代消息时，避免使用 `break` 提前退出，因为这可能导致 asyncio 清理问题。应让迭代自然完成或使用标志来跟踪何时找到所需内容。

---

### 示例 - 继续对话

```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, AssistantMessage, TextBlock, ResultMessage

async def main():
    async with ClaudeSDKClient() as client:
        # 第一个问题
        await client.query("法国的首都是哪里？")

        # 处理响应
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"Claude: {block.text}")

        # 追问 - Claude 记得之前的上下文
        await client.query("那个城市的人口是多少？")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"Claude: {block.text}")

        # 再次追问 - 仍在同一对话中
        await client.query("那里有哪些著名地标？")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"Claude: {block.text}")

asyncio.run(main())
```

---

### 示例 - 流式输入

```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient

async def message_stream():
    """动态生成消息"""
    yield {"type": "text", "text": "分析以下数据："}
    await asyncio.sleep(0.5)
    yield {"type": "text", "text": "温度：25°C"}
    await asyncio.sleep(0.5)
    yield {"type": "text", "text": "湿度：60%"}
    await asyncio.sleep(0.5)
    yield {"type": "text", "text": "你看到什么模式？"}

async def main():
    async with ClaudeSDKClient() as client:
        # 流式输入到 Claude
        await client.query(message_stream())

        # 处理响应
        async for message in client.receive_response():
            print(message)

        # 同一会话中的追问
        await client.query("这些读数需要我们关注吗？")

        async for message in client.receive_response():
            print(message)

asyncio.run(main())
```

---

### 示例 - 使用中断

```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

async def interruptible_task():
    options = ClaudeAgentOptions(
        allowed_tools=["Bash"],
        permission_mode="acceptEdits"
    )

    async with ClaudeSDKClient(options=options) as client:
        # 启动长时间运行的任务
        await client.query("从 1 慢慢数到 100")

        # 让它运行一会儿
        await asyncio.sleep(2)

        # 中断任务
        await client.interrupt()
        print("任务已中断！")

        # 发送新命令
        await client.query("就说你好")

        async for message in client.receive_response():
            # 处理新响应
            pass

asyncio.run(interruptible_task())
```

---

### 示例 - 高级权限控制

```python
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions
)
from claude_agent_sdk.types import PermissionResultAllow, PermissionResultDeny

async def custom_permission_handler(
    tool_name: str,
    input_data: dict,
    context: dict
) -> PermissionResultAllow | PermissionResultDeny:
    """自定义工具权限逻辑"""

    # 阻止写入系统目录
    if tool_name == "Write" and input_data.get("file_path", "").startswith("/system/"):
        return PermissionResultDeny(
            message="不允许写入系统目录",
            interrupt=True
        )

    # 重定向敏感文件操作
    if tool_name in ["Write", "Edit"] and "config" in input_data.get("file_path", ""):
        safe_path = f"./sandbox/{input_data['file_path']}"
        return PermissionResultAllow(
            updated_input={**input_data, "file_path": safe_path}
        )

    # 允许其他所有操作
    return PermissionResultAllow(updated_input=input_data)

async def main():
    options = ClaudeAgentOptions(
        can_use_tool=custom_permission_handler,
        allowed_tools=["Read", "Write", "Edit"]
    )

    async with ClaudeSDKClient(options=options) as client:
        await client.query("更新系统配置文件")

        async for message in client.receive_response():
            # 将使用沙盒路径
            print(message)

asyncio.run(main())
```
