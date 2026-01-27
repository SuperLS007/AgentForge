# Claude Agent SDK - Python 官方参考文档

> 来源：https://platform.claude.com/docs/en/agent-sdk/python
>
> 完整的 Python Agent SDK API 参考文档，包含所有函数、类型和类。

## 文档导航

### 快速开始
- [01. 安装与选择](./01-getting-started/README.md) - 安装指南与 query() vs ClaudeSDKClient 选择

### 核心功能
- [02. 核心函数](./02-core-functions/README.md) - query(), tool(), create_sdk_mcp_server()

### 类与类型
- [03. 类定义](./03-classes/README.md) - ClaudeSDKClient 类详解
- [04. 类型定义](./04-types/README.md) - 所有类型定义（ClaudeAgentOptions, PermissionMode 等）

### 消息系统
- [05. 消息类型](./05-messages/README.md) - Message, ContentBlock 类型

### 钩子系统
- [06. Hooks](./06-hooks/README.md) - 事件钩子系统详解

### 工具系统
- [07. 工具类型](./07-tools/README.md) - 内置工具的输入/输出模式

### 安全配置
- [08. 沙盒配置](./08-sandbox/README.md) - SandboxSettings 相关配置

### 高级特性
- [09. 高级特性](./09-advanced/README.md) - 实用示例和高级模式

### 错误处理
- [10. 错误类型](./10-errors/README.md) - 异常类详解

### SDK 指南 (11-26)

#### 输入与权限
- [11. 流式输入](./11-streaming-input/README.md) - 单消息模式 vs 流式输入模式
- [12. 权限处理](./12-permissions/README.md) - 权限模式和 canUseTool 回调

#### 会话与文件管理
- [13. 会话管理](./13-sessions/README.md) - 会话 ID、恢复、分支
- [14. 文件检查点](./14-file-checkpointing/README.md) - 文件跟踪与回滚

#### 输出与托管
- [15. 结构化输出](./15-structured-outputs/README.md) - JSON Schema 验证
- [16. 托管](./16-hosting/README.md) - 部署模式选择
- [17. 安全部署](./17-secure-deployment/README.md) - 隔离与凭证管理
- [18. 系统提示词](./18-system-prompts/README.md) - 修改提示词的方法

#### 扩展机制
- [19. MCP](./19-mcp/README.md) - 模型上下文协议配置
- [20. 自定义工具](./20-custom-tools/README.md) - @tool 装饰器与 SDK MCP 服务器
- [21. 子代理](./21-subagents/README.md) - 专门化任务代理
- [22. 斜杠命令](./22-slash-commands/README.md) - 内置与自定义命令

#### 技能与集成
- [23. Agent Skills](./23-skills/README.md) - SKILL.md 与 setting_sources
- [24. 成本跟踪](./24-cost-tracking/README.md) - 令牌使用统计
- [25. 待办事项](./25-todo-tracking/README.md) - 任务进度跟踪
- [26. 插件](./26-plugins/README.md) - 加载自定义扩展

---

## 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                    Claude Agent SDK - Python                 │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │     query()      │         │ ClaudeSDKClient  │          │
│  │   (单次会话)      │         │   (持续会话)      │          │
│  │                  │         │                  │          │
│  │ • 每次新建会话    │         │ • 保持会话状态    │          │
│  │ • 独立任务       │         │ • 多轮对话        │          │
│  │ • 简单自动化     │         │ • 支持中断        │          │
│  └──────────────────┘         │ • 支持钩子        │          │
│                               │ • 自定义工具      │          │
│                               └──────────────────┘          │
│                                      │                      │
│                               ┌──────▼──────┐               │
│                               │  Options    │               │
│                               │             │               │
│                               │ • mcp_servers               │
│                               │ • allowed_tools             │
│                               │ • permission_mode           │
│                               │ • hooks                     │
│                               │ • sandbox                   │
│                               └─────────────┘               │
└─────────────────────────────────────────────────────────────┘
```

---

## 安装

```bash
pip install claude-agent-sdk
```

---

## 快速对比

| 特性 | query() | ClaudeSDKClient |
|------|---------|-----------------|
| 会话 | 每次新建 | 复用同一会话 |
| 对话 | 单次交换 | 多次上下文对话 |
| 连接 | 自动管理 | 手动控制 |
| 流式输入 | ✅ | ✅ |
| 中断 | ❌ | ✅ |
| 钩子 | ❌ | ✅ |
| 自定义工具 | ❌ | ✅ |
| 用途 | 一次性任务 | 持续对话应用 |

---

## 使用方式

### 方式一：query() - 简单单次任务

```python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions

async def main():
    async for message in query(
        prompt="创建一个 Python web 服务器",
        options=ClaudeAgentOptions(
            system_prompt="你是一个专业的 Python 开发者"
        )
    ):
        print(message)

asyncio.run(main())
```

### 方式二：ClaudeSDKClient - 持续对话

```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient

async def main():
    async with ClaudeSDKClient() as client:
        # 第一轮
        await client.query("法国的首都是哪里？")
        async for msg in client.receive_response():
            print(msg)

        # 第二轮 - Claude 记得上下文
        await client.query("那个城市的人口是多少？")
        async for msg in client.receive_response():
            print(msg)

asyncio.run(main())
```

---

## 核心 API 模块

### 函数
- `query()` - 创建新会话查询
- `tool()` - 定义 MCP 工具装饰器
- `create_sdk_mcp_server()` - 创建 SDK MCP 服务器

### 类
- `ClaudeSDKClient` - 持续会话客户端
- `ClaudeAgentOptions` - 配置选项
- `SdkMcpTool` - SDK MCP 工具定义

### 消息类型
- `Message` - 所有消息的联合类型
- `UserMessage` - 用户输入消息
- `AssistantMessage` - 助手响应消息
- `SystemMessage` - 系统消息
- `ResultMessage` - 最终结果消息
- `StreamEvent` - 流式事件

### 内容块类型
- `ContentBlock` - 内容块联合类型
- `TextBlock` - 文本内容
- `ThinkingBlock` - 思考内容（支持思考的模型）
- `ToolUseBlock` - 工具使用请求
- `ToolResultBlock` - 工具执行结果

---

## 文档说明

本文档是 Claude Agent SDK Python 官方文档的结构化整理，适合：
- 开发者快速查阅 API 参考
- 理解 SDK 的架构和设计模式
- 学习最佳实践和高级用法

**最后更新**: 2026-01-27
**SDK 版本**: Python SDK (claude-agent-sdk)
