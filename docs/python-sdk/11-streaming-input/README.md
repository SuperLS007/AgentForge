# 11. 流式输入 (Streaming Input)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/streaming-vs-single-mode
>
> 理解 Claude Agent SDK 的两种输入模式及何时使用每种模式

## 目录

1. [概述](#概述)
2. [流式输入模式（推荐）](#流式输入模式推荐)
3. [单消息输入](#单消息输入)
4. [模式对比](#模式对比)
5. [实现示例](#实现示例)

---

## 概述

Claude Agent SDK 支持两种不同的输入模式来与代理交互：

- **流式输入模式**（默认和推荐）- 一个持久的、交互式的会话
- **单消息输入** - 使用会话状态和恢复的一次性查询

本指南解释了每种模式的差异、优势和用例，以帮助您为应用程序选择正确的方法。

---

## 流式输入模式（推荐）

流式输入模式是使用 Claude Agent SDK 的**首选**方式。它提供对代理功能的完全访问，并支持丰富的交互式体验。

### 工作原理

流式输入模式允许代理作为一个长期运行的进程运行，接收用户输入、处理中断、显示权限请求并处理会话管理。

### 优势

| 特性 | 描述 |
|------|------|
| 图像上传 | 直接将图像附加到消息中以进行视觉分析和理解 |
| 队列消息 | 发送多条按顺序处理的消息，具有中断能力 |
| 工具集成 | 在会话期间完全访问所有工具和自定义 MCP 服务器 |
| 钩子支持 | 使用生命周期钩子在各个点自定义行为 |
| 实时反馈 | 查看生成的响应，而不仅仅是最终结果 |
| 上下文持久性 | 自然地在多个回合中保持对话上下文 |

---

## 单消息输入

单消息输入更简单但功能更受限。

### 何时使用单消息输入

在以下情况下使用单消息输入：

- 您需要一次性响应
- 您不需要图像附件、钩子等
- 您需要在无状态环境中运行，例如 lambda 函数

### 限制

单消息输入模式**不**支持：

- 消息中的直接图像附件
- 动态消息队列
- 实时中断
- 钩子集成
- 自然的多轮对话

---

## 模式对比

| 特性 | 流式输入模式 | 单消息输入 |
|------|-------------|-----------|
| 会话持久性 | 持久会话 | 一次性查询 |
| 图像附件 | 支持 | 不支持 |
| 钩子集成 | 支持 | 不支持 |
| 实时中断 | 支持 | 不支持 |
| 消息队列 | 支持 | 不支持 |
| 工具访问 | 完全访问 | 有限访问 |
| 复杂度 | 较高 | 较低 |
| 推荐场景 | 交互式应用 | 简单任务 |

---

## 实现示例

### 流式输入模式（Python）

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async def generate_messages():
    """流式输入生成器函数"""
    # 第一条消息
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": "分析此代码库的安全问题"
        }
    }

    # 等待条件或用户输入
    await asyncio.sleep(2)

    # 跟进消息
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": "现在关注认证问题"
        }
    }

# 处理流式响应
async for message in query(
    prompt=generate_messages(),
    options=ClaudeAgentOptions(
        max_turns=10,
        allowed_tools=["Read", "Grep"]
    )
):
    if message.type == "result":
        print(message.result)
```

### 单消息输入（Python）

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 简单单次查询
async for message in query(
    prompt="解释认证流程",
    options=ClaudeAgentOptions(
        max_turns=1,
        allowed_tools=["Read", "Grep"]
    )
):
    if message.type == "result":
        print(message.result)

# 使用会话管理继续对话
async for message in query(
    prompt="现在解释授权过程",
    options=ClaudeAgentOptions(
        resume=True,  # 继续之前的会话
        max_turns=1
    )
):
    if message.type == "result":
        print(message.result)
```

### 流式输入带图像（Python）

```python
from claude_agent_sdk import query, ClaudeAgentOptions
import base64

async def generate_messages_with_image():
    """带图像的流式输入"""
    # 首先发送文本
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": "分析这个代码库"
        }
    }

    # 读取图像文件
    with open("diagram.png", "rb") as f:
        image_data = base64.b64encode(f.read()).decode()

    # 发送带图像的消息
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "审查这个架构图"
                },
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": image_data
                    }
                }
            ]
        }
    }

async for message in query(
    prompt=generate_messages_with_image(),
    options=ClaudeAgentOptions(max_turns=10)
):
    print(message)
```

---

## 最佳实践

### 选择正确的模式

1. **使用流式输入模式**当：
   - 构建交互式聊天界面
   - 需要实时用户反馈
   - 需要处理图像附件
   - 需要使用钩子进行自定义行为
   - 需要支持会话中断

2. **使用单消息输入**当：
   - 构建简单的 API 端点
   - 处理一次性任务
   - 运行在无状态环境（如 lambda）
   - 不需要复杂的会话管理

### 流式输入模式建议

- 使用生成器函数来管理消息流
- 在消息之间添加适当的延迟以避免速率限制
- 使用会话管理功能来保持上下文
- 处理中断和错误情况

---

## 相关资源

- [会话管理](../13-sessions/README.md) - 了解如何管理持久会话
- [钩子系统](../06-hooks/README.md) - 使用钩子自定义行为
- [权限处理](../12-permissions/README.md) - 控制工具使用权限

---

**最后更新**: 2026-01-27
