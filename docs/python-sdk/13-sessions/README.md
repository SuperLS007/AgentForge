# 13. 会话管理 (Session Management)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/sessions
>
> 了解 Claude Agent SDK 如何处理会话和会话恢复

## 目录

1. [概述](#概述)
2. [会话工作原理](#会话工作原理)
3. [获取会话 ID](#获取会话-id)
4. [恢复会话](#恢复会话)
5. [分叉会话](#分叉会话)
6. [实现示例](#实现示例)

---

## 概述

Claude Agent SDK 提供会话管理功能，用于处理对话状态和恢复。会话允许您在多次交互中继续对话，同时保持完整的上下文。

### 会话功能

- **持久化上下文** - 在多次交互中保持对话历史
- **会话恢复** - 从先前的对话状态继续
- **会话分叉** - 从同一起点探索不同方法
- **会话 ID 追踪** - 识别和管理不同的会话

---

## 会话工作原理

当您开始新查询时，SDK 会自动创建一个会话，并在初始系统消息中返回会话 ID。您可以捕获此 ID 以便稍后恢复会话。

```
┌─────────────────────────────────────────────────────────────┐
│                      会话生命周期                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  用户查询                                                    │
│      │                                                      │
│      ▼                                                      │
│  ┌──────────────┐                                          │
│  │ 创建新会话    │ ← SDK 自动创建唯一会话 ID                 │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 系统初始化消息 │ ← 返回 session_id                        │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 对话执行      │                                          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ├─────────────────┐                                │
│         │                 │                                │
│         ▼                 ▼                                │
│  ┌──────────────┐  ┌──────────────┐                        │
│  │ 继续会话      │  │ 分叉会话      │                        │
│  │ (resume)     │  │ (fork)       │                        │
│  └──────────────┘  └──────────────┘                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 获取会话 ID

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

session_id = None

async for message in query(
    prompt="帮我构建一个 Web 应用程序",
    options=ClaudeAgentOptions(
        model="sonnet"
    )
):
    # 第一条消息是包含会话 ID 的系统初始化消息
    if message.type == 'system' and message.subtype == 'init':
        session_id = message.session_id
        print(f"会话已启动，ID: {session_id}")
        # 您可以保存此 ID 以便稍后恢复

    # 处理其他消息...
    print(message)

# 稍后，您可以使用保存的 session_id 来恢复
if session_id:
    resumed_response = query(
        prompt="从我们停下的地方继续",
        options=ClaudeAgentOptions(
            resume=session_id
        )
    )
```

### TypeScript 示例

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

let sessionId: string | undefined;

const response = query({
  prompt: "帮我构建一个 Web 应用程序",
  options: {
    model: "claude-sonnet-4-5"
  }
});

for await (const message of response) {
  // 第一条消息是包含会话 ID 的系统初始化消息
  if (message.type === 'system' && message.subtype === 'init') {
    sessionId = message.session_id;
    console.log(`会话已启动，ID: ${sessionId}`);
    // 您可以保存此 ID 以便稍后恢复
  }

  // 处理其他消息...
  console.log(message);
}

// 稍后，您可以使用保存的 sessionId 来恢复
if (sessionId) {
  const resumedResponse = query({
    prompt: "从我们停下的地方继续",
    options: {
      resume: sessionId
    }
  });
}
```

---

## 恢复会话

SDK 支持从先前的对话状态恢复会话，实现连续的开发工作流程。使用 `resume` 选项和会话 ID 来继续之前的对话。

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 使用会话 ID 恢复之前的会话
async for message in query(
    prompt="从我们停下的地方继续实现身份验证系统",
    options=ClaudeAgentOptions(
        resume="session-xyz",  # 来自之前对话的会话 ID
        model="sonnet",
        allowed_tools=["Read", "Edit", "Write", "Glob", "Grep", "Bash"]
    )
):
    # 对话继续，包含之前会话的完整上下文
    print(message)
```

### 恢复会话时的行为

当您恢复会话时，SDK 会自动处理：
- 加载对话历史
- 恢复上下文
- 保持之前的状态
- 让 Claude 能够从停下的地方准确继续

---

## 分叉会话

恢复会话时，您可以选择继续原始会话或将其分叉到新分支。默认情况下，恢复会继续原始会话。

### 何时分叉会话

分叉在以下情况下很有用：

- 从同一起点探索不同方法
- 创建多个对话分支而不修改原始对话
- 测试更改而不影响原始会话历史
- 为不同实验维护单独的对话路径

### 分叉与继续对比

| 行为 | `fork_session: false`（默认） | `fork_session: true` |
|------|------------------------------|---------------------|
| **会话 ID** | 与原始相同 | 生成新会话 ID |
| **历史** | 追加到原始会话 | 从恢复点创建新分支 |
| **原始会话** | 被修改 | 保持不变 |
| **使用场景** | 继续线性对话 | 分支探索替代方案 |

### 分叉会话示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 首先，捕获会话 ID
session_id = None

async for message in query(
    prompt="帮我设计一个 REST API",
    options=ClaudeAgentOptions(model="sonnet")
):
    if message.type == 'system' and message.subtype == 'init':
        session_id = message.session_id
        print(f"原始会话: {session_id}")

# 分叉会话以尝试不同方法
async for message in query(
    prompt="现在让我们将其重新设计为 GraphQL API",
    options=ClaudeAgentOptions(
        resume=session_id,
        fork_session=True,  # 创建新会话 ID
        model="sonnet"
    )
):
    if message.type == 'system' and message.subtype == 'init':
        print(f"分叉会话: {message.session_id}")
        # 这将是一个不同的会话 ID

# 原始会话保持不变，仍可恢复
async for message in query(
    prompt="为 REST API 添加身份验证",
    options=ClaudeAgentOptions(
        resume=session_id,
        fork_session=False,  # 继续原始会话（默认）
        model="sonnet"
    )
):
    print(message)
```

---

## 实现示例

### 完整的会话管理流程

```python
from claude_agent_sdk import query, ClaudeAgentOptions
import asyncio

class SessionManager:
    """会话管理器示例"""

    def __init__(self):
        self.sessions = {}

    async def start_session(self, prompt: str) -> str:
        """启动新会话并返回会话 ID"""
        session_id = None

        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(model="sonnet")
        ):
            if message.type == 'system' and message.subtype == 'init':
                session_id = message.session_id
                self.sessions[session_id] = {
                    "created_at": asyncio.get_event_loop().time(),
                    "forks": []
                }
                print(f"✓ 新会话创建: {session_id}")

            # 处理其他消息
            if message.type == 'result':
                print(f"结果: {message.content}")

        return session_id

    async def continue_session(self, session_id: str, prompt: str):
        """继续现有会话"""
        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                resume=session_id,
                model="sonnet"
            )
        ):
            if message.type == 'result':
                print(f"结果: {message.content}")

    async def fork_session(self, session_id: str, prompt: str) -> str:
        """分叉会话并返回新会话 ID"""
        fork_id = None

        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                resume=session_id,
                fork_session=True,
                model="sonnet"
            )
        ):
            if message.type == 'system' and message.subtype == 'init':
                fork_id = message.session_id
                self.sessions[session_id]["forks"].append(fork_id)
                print(f"✓ 会话分叉: {fork_id} (来自 {session_id})")

            if message.type == 'result':
                print(f"结果: {message.content}")

        return fork_id

# 使用示例
async def main():
    manager = SessionManager()

    # 启动新会话
    session_id = await manager.start_session("帮我设计一个用户认证系统")

    # 继续会话
    await manager.continue_session(session_id, "添加密码重置功能")

    # 分叉会话尝试不同方法
    fork_id = await manager.fork_session(
        session_id,
        "让我们重新设计为使用 OAuth 2.0"
    )

    # 原始会话仍可继续
    await manager.continue_session(session_id, "添加双因素认证")

asyncio.run(main())
```

### 会话持久化

```python
from claude_agent_sdk import query, ClaudeAgentOptions
import json
from pathlib import Path

class PersistentSessionManager:
    """持久化会话管理器"""

    def __init__(self, storage_path: str = "sessions.json"):
        self.storage_path = Path(storage_path)
        self.sessions = self._load_sessions()

    def _load_sessions(self) -> dict:
        """从文件加载会话"""
        if self.storage_path.exists():
            with open(self.storage_path, 'r') as f:
                return json.load(f)
        return {}

    def _save_sessions(self):
        """保存会话到文件"""
        with open(self.storage_path, 'w') as f:
            json.dump(self.sessions, f, indent=2)

    async def start_session(self, name: str, prompt: str) -> str:
        """启动并命名新会话"""
        session_id = None

        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(model="sonnet")
        ):
            if message.type == 'system' and message.subtype == 'init':
                session_id = message.session_id
                self.sessions[name] = {
                    "session_id": session_id,
                    "created_at": str(asyncio.get_event_loop().time())
                }
                self._save_sessions()
                print(f"✓ 会话 '{name}' 创建: {session_id}")

        return session_id

    async def resume_session(self, name: str, prompt: str):
        """按名称恢复会话"""
        if name not in self.sessions:
            raise ValueError(f"会话 '{name}' 不存在")

        session_id = self.sessions[name]["session_id"]

        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                resume=session_id,
                model="sonnet"
            )
        ):
            if message.type == 'result':
                print(f"结果: {message.content}")

# 使用示例
async def main():
    manager = PersistentSessionManager()

    # 创建命名会话
    await manager.start_session("auth-system", "设计用户认证系统")

    # 稍后恢复
    await manager.resume_session("auth-system", "添加双因素认证")

asyncio.run(main())
```

---

## 相关资源

- [流式输入](../11-streaming-input/README.md) - 了解输入模式
- [文件检查点](../14-file-checkpointing/README.md) - 使用检查点恢复文件更改
- [权限处理](../12-permissions/README.md) - 控制工具使用权限

---

**最后更新**: 2026-01-27
