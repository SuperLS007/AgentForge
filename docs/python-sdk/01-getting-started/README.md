# 01. 安装与快速开始

## 安装

```bash
pip install claude-agent-sdk
```

---

## 选择方式：query() vs ClaudeSDKClient

Python SDK 提供两种与 Claude Code 交互的方式。

### 快速对比

| 特性 | query() | ClaudeSDKClient |
|------|---------|-----------------|
| **会话** | 每次创建新会话 | 复用同一会话 |
| **对话** | 单次交换 | 同一上下文多次交换 |
| **连接** | 自动管理 | 手动控制 |
| **流式输入** | ✅ 支持 | ✅ 支持 |
| **中断** | ❌ 不支持 | ✅ 支持 |
| **钩子** | ❌ 不支持 | ✅ 支持 |
| **自定义工具** | ❌ 不支持 | ✅ 支持 |
| **继续对话** | ❌ 每次新会话 | ✅ 保持对话 |
| **适用场景** | 一次性任务 | 持续对话 |

---

## 何时使用 query()

**最适合：**
- 不需要对话历史的单次问题
- 不需要前次交换上下文的独立任务
- 简单的自动化脚本
- 每次想要全新开始

### query() 示例

```python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions

async def main():
    options = ClaudeAgentOptions(
        system_prompt="你是一个专业的 Python 开发者",
        permission_mode='acceptEdits',
        cwd="/home/user/project"
    )

    async for message in query(
        prompt="创建一个 Python web 服务器",
        options=options
    ):
        print(message)

asyncio.run(main())
```

---

## 何时使用 ClaudeSDKClient

**最适合：**
- **持续对话** - 需要 Claude 记住上下文
- **追问** - 基于之前回答构建
- **交互式应用** - 聊天界面、REPL
- **响应驱动逻辑** - 下一步操作依赖 Claude 的响应
- **会话控制** - 显式管理对话生命周期

### ClaudeSDKClient 示例

```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, AssistantMessage, TextBlock

async def main():
    async with ClaudeSDKClient() as client:
        # 第一个问题
        await client.query("法国的首都是哪里？")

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

## ClaudeSDKClient 流式输入示例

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

        async for message in client.receive_response():
            print(message)

        # 同一会话中的追问
        await client.query("这些读数需要我们关注吗？")

        async for message in client.receive_response():
            print(message)

asyncio.run(main())
```

---

## ClaudeSDKClient 中断示例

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
            pass

asyncio.run(interruptible_task())
```

---

## 高级权限控制示例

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

---

## 上下文管理器支持

客户端可以用作异步上下文管理器，实现自动连接管理：

```python
async with ClaudeSDKClient() as client:
    await client.query("你好 Claude")
    async for message in client.receive_response():
        print(message)
```

> **重要**：迭代消息时，避免使用 `break` 提前退出，因为这可能导致 asyncio 清理问题。应让迭代自然完成或使用标志来跟踪何时找到所需内容。
