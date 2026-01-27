# 02. 核心函数

Python SDK 提供三个核心函数用于与 Claude Code 交互。

---

## 1. query()

为每次与 Claude Code 的交互创建新会话。返回一个异步迭代器，按到达顺序生成消息。每次调用 `query()` 都会全新开始，不记住之前的交互。

### 函数签名

```python
async def query(
    *,
    prompt: str | AsyncIterable[dict[str, Any]],
    options: ClaudeAgentOptions | None = None
) -> AsyncIterator[Message]
```

### 参数

| 参数 | 类型 | 描述 |
|------|------|------|
| `prompt` | `str \| AsyncIterable[dict]` | 输入提示，可以是字符串或用于流模式的异步可迭代对象 |
| `options` | `ClaudeAgentOptions \| None` | 可选配置对象（默认为 `ClaudeAgentOptions()`） |

### 返回值

返回一个 `AsyncIterator[Message]`，生成对话中的消息。

### 示例 - 带选项的查询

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

## 2. tool()

用于定义具有类型安全的 MCP 工具的装饰器。

### 函数签名

```python
def tool(
    name: str,
    description: str,
    input_schema: type | dict[str, Any]
) -> Callable[[Callable[[Any], Awaitable[dict[str, Any]]]], SdkMcpTool[Any]]
```

### 参数

| 参数 | 类型 | 描述 |
|------|------|------|
| `name` | `str` | 工具的唯一标识符 |
| `description` | `str` | 工具功能的可读描述 |
| `input_schema` | `type \| dict[str, Any]` | 定义工具输入参数的模式（见下方） |

### 输入模式选项

**1. 简单类型映射**（推荐）：

```python
{"text": str, "count": int, "enabled": bool}
```

**2. JSON Schema 格式**（用于复杂验证）：

```python
{
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "count": {"type": "integer", "minimum": 0}
    },
    "required": ["text"]
}
```

### 返回值

一个装饰器函数，包装工具实现并返回 `SdkMcpTool` 实例。

### 示例

```python
from claude_agent_sdk import tool
from typing import Any

@tool("greet", "问候用户", {"name": str})
async def greet(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "content": [{
            "type": "text",
            "text": f"你好, {args['name']}!"
        }]
    }
```

---

## 3. create_sdk_mcp_server()

创建在 Python 应用程序内运行的进程内 MCP 服务器。

### 函数签名

```python
def create_sdk_mcp_server(
    name: str,
    version: str = "1.0.0",
    tools: list[SdkMcpTool[Any]] | None = None
) -> McpSdkServerConfig
```

### 参数

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `name` | `str` | - | 服务器的唯一标识符 |
| `version` | `str` | `"1.0.0"` | 服务器版本字符串 |
| `tools` | `list[SdkMcpTool[Any]] \| None` | `None` | 使用 `@tool` 装饰器创建的工具函数列表 |

### 返回值

返回一个 `McpSdkServerConfig` 对象，可以传递给 `ClaudeAgentOptions.mcp_servers`。

### 示例

```python
from claude_agent_sdk import tool, create_sdk_mcp_server

@tool("add", "两个数相加", {"a": float, "b": float})
async def add(args):
    return {
        "content": [{
            "type": "text",
            "text": f"和: {args['a'] + args['b']}"
        }]
    }

@tool("multiply", "两个数相乘", {"a": float, "b": float})
async def multiply(args):
    return {
        "content": [{
            "type": "text",
            "text": f"积: {args['a'] * args['b']}"
        }]
    }

calculator = create_sdk_mcp_server(
    name="calculator",
    version="2.0.0",
    tools=[add, multiply]  # 传入装饰后的函数
)

# 与 Claude 一起使用
options = ClaudeAgentOptions(
    mcp_servers={"calc": calculator},
    allowed_tools=["mcp__calc__add", "mcp__calc__multiply"]
)
```

---

## 完整示例：自定义工具与 SDK 服务器

```python
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    tool,
    create_sdk_mcp_server,
    AssistantMessage,
    TextBlock
)
import asyncio
from typing import Any

# 使用 @tool 装饰器定义自定义工具
@tool("calculate", "执行数学计算", {"expression": str})
async def calculate(args: dict[str, Any]) -> dict[str, Any]:
    try:
        result = eval(args["expression"], {"__builtins__": {}})
        return {
            "content": [{
                "type": "text",
                "text": f"结果: {result}"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"错误: {str(e)}"
            }],
            "is_error": True
        }

@tool("get_time", "获取当前时间", {})
async def get_time(args: dict[str, Any]) -> dict[str, Any]:
    from datetime import datetime
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "content": [{
            "type": "text",
            "text": f"当前时间: {current_time}"
        }]
    }

async def main():
    # 使用自定义工具创建 SDK MCP 服务器
    my_server = create_sdk_mcp_server(
        name="utilities",
        version="1.0.0",
        tools=[calculate, get_time]
    )

    # 配置带有服务器的选项
    options = ClaudeAgentOptions(
        mcp_servers={"utils": my_server},
        allowed_tools=[
            "mcp__utils__calculate",
            "mcp__utils__get_time"
        ]
    )

    # 使用 ClaudeSDKClient 进行交互式工具使用
    async with ClaudeSDKClient(options=options) as client:
        await client.query("123 * 456 是多少？")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"计算: {block.text}")

        # 跟进时间查询
        await client.query("现在几点？")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"时间: {block.text}")

asyncio.run(main())
```

---

## 函数使用场景总结

| 函数 | 使用场景 | 返回类型 |
|------|----------|----------|
| `query()` | 单次查询任务 | `AsyncIterator[Message]` |
| `tool()` | 定义可复用的 MCP 工具 | 装饰器 → `SdkMcpTool` |
| `create_sdk_mcp_server()` | 创建进程内 MCP 服务器 | `McpSdkServerConfig` |
