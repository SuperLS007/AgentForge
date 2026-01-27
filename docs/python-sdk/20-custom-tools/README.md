# 20. 自定义工具 (Custom Tools)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/custom-tools
>
> 构建和集成自定义工具以扩展 Claude Agent SDK 功能

## 概述

自定义工具允许您通过进程内 MCP 服务器使用自己的功能扩展 Claude Code 的能力。

### 工具命名规范

- 格式：`mcp__<server>__<tool>`
- 示例：`mcp__my-tools__get_weather`

---

## 创建自定义工具

使用 `create_sdk_mcp_server` 和 `@tool` 装饰器：

```python
from claude_agent_sdk import tool, create_sdk_mcp_server, ClaudeAgentOptions

@tool("get_weather", "获取某个位置的当前温度", {"latitude": float, "longitude": float})
async def get_weather(args):
    response = await fetch(
        f"https://api.open-meteo.com/v1/forecast?latitude={args['latitude']}&longitude={args['longitude']}&current=temperature_2m"
    )
    data = await response.json()
    return {
        "content": [{
            "type": "text",
            "text": f"温度：{data['current']['temperature_2m']}°C"
        }]
    }

# 创建服务器
custom_server = create_sdk_mcp_server(
    name="my-custom-tools",
    version="1.0.0",
    tools=[get_weather]
)
```

---

## 使用自定义工具

### 重要：需要流式输入

自定义 MCP 工具需要流式输入模式。必须使用异步生成器：

```python
async def generate_messages():
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": "旧金山的天气怎么样？"
        }
    }

async for message in query(
    prompt=generate_messages(),
    options=ClaudeAgentOptions(
        mcp_servers={"my-custom-tools": custom_server},
        allowed_tools=["mcp__my-custom-tools__get_weather"]
    )
):
    print(message)
```

---

## 工具限制

通过 `allowed_tools` 控制 Claude 可以使用哪些工具：

```python
options=ClaudeAgentOptions(
    mcp_servers={"utilities": multi_tool_server},
    allowed_tools=[
        "mcp__utilities__calculate",
        "mcp__utilities__translate"
        # 不允许的工具不会被使用
    ]
)
```

---

## 错误处理

```python
@tool("fetch_data", "从 API 获取数据", {"endpoint": str})
async def fetch_data(args):
    try:
        response = await fetch(args["endpoint"])
        if not response.ok:
            return {
                "content": [{
                    "type": "text",
                    "text": f"API 错误：{response.status}"
                }]
            }
        data = await response.json()
        return {
            "content": [{
                "type": "text",
                "text": json.dumps(data, ensure_ascii=False)
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"获取数据失败：{str(e)}"
            }]
        }
```

---

## 相关资源

- [MCP 文档](../19-mcp/README.md) - MCP 服务器配置
- [Python SDK 参考](../README.md) - 完整 API 文档

**最后更新**: 2026-01-27
