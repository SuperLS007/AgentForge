# 16. 托管 Agent SDK (Hosting)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/hosting
>
> 在生产环境中部署和托管 Claude Agent SDK

## 目录

1. [概述](#概述)
2. [托管要求](#托管要求)
3. [理解 SDK 架构](#理解-sdk-架构)
4. [沙箱提供商选项](#沙箱提供商选项)
5. [生产部署模式](#生产部署模式)
6. [常见问题](#常见问题)

---

## 概述

Claude Agent SDK 与传统的无状态 LLM API 不同，它维护对话状态并在持久环境中执行命令。本指南涵盖了 SDK 代理在生产中部署的架构、托管考虑事项和最佳实践。

> 有关超越基本沙箱的安全加固——包括网络控制、凭证管理和隔离选项——请参阅 [安全部署](../17-secure-deployment/README.md)。

---

## 托管要求

### 基于容器的沙箱

为了安全和隔离，SDK 应在沙箱容器环境中运行。这提供了进程隔离、资源限制、网络控制和临时文件系统。

SDK 还支持程序化沙箱配置用于命令执行。

### 系统要求

每个 SDK 实例需要：

#### 运行时依赖

- Python 3.10+（用于 Python SDK）或 Node.js 18+（用于 TypeScript SDK）
- Node.js（Claude Code CLI 必需）
- Claude Code CLI：`npm install -g @anthropic-ai/claude-code`

#### 资源分配

- 推荐：1GiB RAM、5GiB 磁盘和 1 个 CPU（根据您的任务需要调整）

#### 网络访问

- 出站 HTTPS 到 `api.anthropic.com`
- 可选：访问 MCP 服务器或外部工具

---

## 理解 SDK 架构

与无状态 API 调用不同，Claude Agent SDK 作为**长运行进程**运行，该进程：

- **在持久 shell 环境中执行命令**
- **在工作目录中管理文件操作**
- **处理工具执行**，包含来自先前交互的上下文

```
┌─────────────────────────────────────────────────────────────┐
│                    SDK 架构概览                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │            您的应用程序 (HTTP/WebSocket)             │   │
│  └──────────────────────┬──────────────────────────────┘   │
│                         │                                  │
│                         ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Agent SDK (Python/TypeScript)          │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │   │
│  │  │ 会话管理      │  │ 工具执行     │  │ 状态持久化   │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘ │   │
│  └──────────────────────┬──────────────────────────────┘   │
│                         │                                  │
│                         ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │           Claude Code CLI (长运行进程)               │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │   │
│  │  │ Shell 环境   │  │ 文件系统     │  │ 工具集成     │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘ │   │
│  └──────────────────────┬──────────────────────────────┘   │
│                         │                                  │
│                         ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                沙箱/容器环境                          │   │
│  │  • 进程隔离    • 资源限制    • 网络控制              │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 沙箱提供商选项

多个提供商专门提供用于 AI 代码执行的安全容器环境：

| 提供商 | 描述 |
|--------|------|
| **Cloudflare Sandboxes** | 边缘计算沙箱 |
| **Modal Sandboxes** | 专注于数据科学的沙箱 |
| **Daytona** | 开发环境沙箱 |
| **E2B** | 代码执行沙箱 |
| **Fly Machines** | 轻量级容器 |
| **Vercel Sandbox** | 无服务器沙箱 |

> 有关自托管选项（Docker、gVisor、Firecracker）和详细隔离配置，请参阅 [安全部署](../17-secure-deployment/README.md) 中的隔离技术。

---

## 生产部署模式

### 模式 1：临时会话 (Ephemeral)

为每个用户任务创建一个新容器，完成后销毁它。

#### 特点

- 每个任务创建新容器
- 任务完成后销毁
- 无状态设计

#### 最适合场景

- 错误调查和修复
- 发票处理
- 翻译任务
- 图像/视频处理

#### 示例架构

```python
# AWS Lambda / 云函数
async def handler(event):
    from claude_agent_sdk import query, ClaudeAgentOptions

    prompt = event.get("prompt")

    async for message in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            model="haiku",  # 快速响应
            max_turns=3
        )
    ):
        if message.type == "result":
            return {"response": message.content}
```

### 模式 2：长运行会话 (Long-running)

为长运行任务维护持久容器实例。通常在容器内根据需求运行**多个** Claude Agent 进程。

#### 特点

- 持久容器实例
- 多个 Agent 进程
- 状态保持

#### 最适合场景

- 电子邮件代理
- 网站构建器
- 高频聊天机器人

#### 示例架构

```python
from fastapi import FastAPI
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

app = FastAPI()
# 全局客户端池
clients = {}

@app.on_event("startup")
async def startup():
    """启动时创建客户端"""
    clients["default"] = ClaudeSDKClient(
        options=ClaudeAgentOptions(
            model="sonnet",
            max_turns=10
        )
    )

@app.post("/chat")
async def chat(prompt: str, session_id: str = None):
    """处理聊天请求"""
    client = clients["default"]

    if session_id:
        client = client.fork(session_id)

    response = await client.send(prompt)
    return {
        "response": response.content,
        "session_id": client.session_id
    }
```

### 模式 3：混合会话 (Hybrid)

临时容器，使用历史和状态进行补充，可能来自数据库或 SDK 的会话恢复功能。

#### 特点

- 临时容器
- 状态持久化到数据库
- 会话恢复功能

#### 最适合场景

- 个人项目经理
- 深度研究
- 客户支持代理

### 模式 4：单个容器 (Single Container)

在一个全局容器中运行多个 Claude Agent SDK 进程。

#### 特点

- 所有进程共享容器
- 需要防止冲突
- 最不受欢迎的模式

#### 最适合场景

- 模拟（在模拟中相互交互的代理）

---

## 常见问题

### 如何与沙箱通信？

在容器中托管时，暴露端口以与您的 SDK 实例通信。您的应用程序可以为外部客户端暴露 HTTP/WebSocket 端点，而 SDK 在容器内部运行。

### 托管容器的成本是多少？

服务代理的主要成本是令牌，容器根据您配置的内容而异，但最低成本大约是每小时 5 美分。

### 何时关闭空闲容器？

根据用户响应可能的频率来调整空闲超时。不同的沙箱提供商允许您设置不同的条件。

### 如何监控容器健康和代理性能？

容器只是服务器，您用于后端的相同日志记录基础设施将适用于容器。

### 代理会话在超时前可以运行多长时间？

代理会话不会超时，但建议设置 `max_turns` 属性以防止 Claude 陷入循环。

---

## 相关资源

- [安全部署](../17-secure-deployment/README.md) - 网络控制、凭证管理和隔离加固
- [会话管理](../13-sessions/README.md) - 了解会话管理
- [权限处理](../12-permissions/README.md) - 配置工具权限
- [MCP 集成](../19-mcp/README.md) - 使用自定义工具扩展

---

**最后更新**: 2026-01-27
