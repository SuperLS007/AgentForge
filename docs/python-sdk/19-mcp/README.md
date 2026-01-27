# 19. SDK 中的 MCP (Model Context Protocol)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/mcp
>
> 使用模型上下文协议服务器通过自定义工具扩展 Claude Code

## 目录

1. [概述](#概述)
2. [基本配置](#基本配置)
3. [传输类型](#传输类型)
4. [在 SDK 中使用 MCP 服务器](#在-sdk-中使用-mcp-服务器)
5. [资源管理](#资源管理)
6. [身份验证](#身份验证)
7. [错误处理](#错误处理)
8. [SDK MCP 服务器](#sdk-mcp-服务器)

---

## 概述

模型上下文协议（MCP）服务器通过自定义工具和功能扩展 Claude Code。MCP 可以作为外部进程运行，通过 HTTP/SSE 连接，或直接在您的 SDK 应用程序中执行。

### MCP 工具命名规范

MCP 工具始终使用格式：`mcp__<server>__<action>`

例如：
- `mcp__filesystem__list_files`
- `mcp__database__query`

---

## 基本配置

### .mcp.json 配置

在项目根目录的 `.mcp.json` 中配置 MCP 服务器：

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-filesystem"],
      "env": {
        "ALLOWED_PATHS": "/Users/me/projects"
      }
    }
  }
}
```

---

## 传输类型

### stdio 服务器

通过 stdin/stdout 通信的外部进程：

```json
{
  "mcpServers": {
    "my-tool": {
      "command": "node",
      "args": ["./my-mcp-server.js"],
      "env": {
        "DEBUG": "${DEBUG:-false}"
      }
    }
  }
}
```

### HTTP/SSE 服务器

具有网络通信的远程服务器：

```json
{
  "mcpServers": {
    "remote-api": {
      "type": "sse",
      "url": "https://api.example.com/mcp/sse",
      "headers": {
        "Authorization": "Bearer ${API_TOKEN}"
      }
    },
    "http-service": {
      "type": "http",
      "url": "https://api.example.com/mcp",
      "headers": {
        "X-API-Key": "${API_KEY}"
      }
    }
  }
}
```

### SDK MCP 服务器

在您的应用程序中运行的进程内服务器。

---

## 在 SDK 中使用 MCP 服务器

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="列出我的项目中的文件",
    options=ClaudeAgentOptions(
        mcp_servers={
            "filesystem": {
                "command": "npx",
                "args": ["@modelcontextprotocol/server-filesystem"],
                "env": {
                    "ALLOWED_PATHS": "/Users/me/projects"
                }
            }
        },
        allowed_tools=["mcp__filesystem__list_files"]
    )
):
    if message.type == "result" and message.subtype == "success":
        print(message.result)
```

### TypeScript 示例

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

for await (const message of query({
  prompt: "List files in my project",
  options: {
    mcpServers: {
      "filesystem": {
        command: "npx",
        args: ["@modelcontextprotocol/server-filesystem"],
        env: {
          ALLOWED_PATHS: "/Users/me/projects"
        }
      }
    },
    allowedTools: ["mcp__filesystem__list_files"]
  }
})) {
  if (message.type === "result" && message.subtype === "success") {
    console.log(message.result);
  }
}
```

---

## 资源管理

MCP 服务器可以公开 Claude 可以列出和读取的资源：

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 列出可用资源
async for message in query(
    prompt="数据库服务器有哪些可用资源？",
    options=ClaudeAgentOptions(
        mcp_servers={
            "database": {
                "command": "npx",
                "args": ["@modelcontextprotocol/server-database"]
            }
        },
        allowed_tools=["mcp__list_resources", "mcp__read_resource"]
    )
):
    if message.type == "result":
        print(message.result)
```

---

## 身份验证

### 环境变量

```json
{
  "mcpServers": {
    "secure-api": {
      "type": "sse",
      "url": "https://api.example.com/mcp",
      "headers": {
        "Authorization": "Bearer ${API_TOKEN}",
        "X-API-Key": "${API_KEY:-default-key}"
      }
    }
  }
}
```

### 设置环境变量

```python
import os

os.environ["API_TOKEN"] = "your-token"
os.environ["API_KEY"] = "your-key"
```

### OAuth2 身份验证

目前不支持客户端内的 OAuth2 MCP 身份验证。

---

## 错误处理

优雅地处理 MCP 连接失败：

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="处理数据",
    options=ClaudeAgentOptions(
        mcp_servers={
            "data-processor": {
                "command": "node",
                "args": ["./data-processor-mcp.js"]
            }
        }
    )
):
    if message.type == "system" and message.subtype == "init":
        # 检查 MCP 服务器状态
        if hasattr(message, 'mcp_servers'):
            failed_servers = [
                s for s in message.mcp_servers
                if s.get('status') != 'connected'
            ]
            if failed_servers:
                print(f"连接失败: {failed_servers}")

    if message.type == "result" and message.subtype == "error_during_execution":
        print("执行失败")
```

---

## SDK MCP 服务器

### 创建自定义工具

使用 `@tool()` 装饰器创建类型安全的 MCP 工具：

```python
from claude_agent_sdk import tool, create_sdk_mcp_server, ClaudeAgentOptions

# 定义工具
@tool("calculate", "执行数学计算", {"expression": str})
async def calculate(args):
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
async def get_time(args):
    from datetime import datetime
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "content": [{
            "type": "text",
            "text": f"当前时间: {current_time}"
        }]
    }

# 创建服务器
calculator = create_sdk_mcp_server(
    name="calculator",
    version="1.0.0",
    tools=[calculate, get_time]
)

# 使用自定义工具
options = ClaudeAgentOptions(
    mcp_servers={"calc": calculator},
    allowed_tools=[
        "mcp__calc__calculate",
        "mcp__calc__get_time"
    ]
)

async for message in query("123 * 456 是多少？", options=options):
    print(message)
```

---

## 相关资源

- [自定义工具](../07-tools/README.md) - 创建工具的详细指南
- [Python SDK 参考](../README.md) - 完整的 Python API
- [权限处理](../12-permissions/README.md) - 配置工具权限

---

**最后更新**: 2026-01-27
