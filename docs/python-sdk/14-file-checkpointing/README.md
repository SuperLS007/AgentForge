# 14. 文件检查点 (File Checkpointing)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/file-checkpointing
>
> 在代理会话期间跟踪文件更改并将文件恢复到任何先前状态

## 目录

1. [概述](#概述)
2. [检查点的工作原理](#检查点的工作原理)
3. [设置环境变量](#设置环境变量)
4. [启用检查点](#启用检查点)
5. [捕获检查点-uuid-和会话-id)(#捕获检查点-uuid-和会话-id)
6. [回退文件](#回退文件)
7. [常见模式](#常见模式)
8. [限制](#限制)
9. [故障排除](#故障排除)

---

## 概述

文件检查点跟踪在代理会话期间通过 Write、Edit 和 NotebookEdit 工具所做的文件修改，允许您将文件回退到任何先前状态。

### 检查点功能

- **撤销不需要的更改** - 通过将文件恢复到已知的良好状态
- **探索替代方案** - 通过恢复到检查点并尝试不同的方法
- **从错误中恢复** - 当代理进行不正确的修改时

### 支持的工具

| 工具 | 描述 |
|------|------|
| **Write** | 创建新文件或用新内容覆盖现有文件 |
| **Edit** | 对现有文件的特定部分进行有针对性的编辑 |
| **NotebookEdit** | 修改 Jupyter 笔记本（`.ipynb` 文件）中的单元格 |

**重要提示：** 只有通过 Write、Edit 和 NotebookEdit 工具所做的更改才会被跟踪。通过 Bash 命令（如 `echo > file.txt` 或 `sed -i`）所做的更改不会被检查点系统捕获。

---

## 检查点的工作原理

启用文件检查点后，SDK 会在通过 Write、Edit 或 NotebookEdit 工具修改文件之前创建文件备份。响应流中的用户消息包含一个检查点 UUID，您可以将其用作恢复点。

```
┌─────────────────────────────────────────────────────────────┐
│                   文件检查点工作流程                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  代理会话开始                                                │
│      │                                                      │
│      ▼                                                      │
│  ┌──────────────┐                                          │
│  │ 启用检查点    │ ← enable_file_checkpointing=True          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 工具调用      │ ← Write/Edit 修改文件                     │
│  │ Write/Edit   │                                          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 创建备份      │ ← 自动备份原始文件                         │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 用户消息      │ ← 包含 checkpoint UUID                     │
│  │ 带有 UUID    │                                          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 捕获 UUID    │ ← 保存检查点 ID                           │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 继续会话...   │                                          │
│  └──────────────┘                                          │
│         │                                                   │
│         ▼ (如需回退)                                         │
│  ┌──────────────┐                                          │
│  │ 恢复会话      │ ← resume=session_id                       │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 调用回退      │ ← rewind_files(checkpoint_id)              │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 文件已恢复    │                                          │
│  └──────────────┘                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 检查点系统跟踪

- 会话期间创建的文件
- 会话期间修改的文件
- 修改文件的原始内容

当您回退到检查点时：
- 创建的文件将被删除
- 修改的文件将恢复到该时间点的内容

**注意：** 文件回退将磁盘上的文件恢复到先前的状态。它不会回退对话本身。调用 `rewind_files()` 后，对话历史和上下文保持不变。

---

## 设置环境变量

文件检查点需要 `CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING` 环境变量。您可以在运行脚本之前通过命令行设置它，或直接在 SDK 选项中设置。

### 选项 1：通过命令行设置

```bash
export CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING=1
```

### 选项 2：在 SDK 选项中设置

在配置 SDK 时通过 `env` 选项传递环境变量：

```python
import os

options = ClaudeAgentOptions(
    enable_file_checkpointing=True,
    env={**os.environ, "CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING": "1"}
)
```

---

## 启用检查点

配置您的 SDK 选项以启用检查点并接收检查点 UUID：

| 选项 | Python | TypeScript | 描述 |
|------|--------|------------|------|
| 启用检查点 | `enable_file_checkpointing=True` | `enableFileCheckpointing: true` | 跟踪文件更改以便回退 |
| 接收检查点 UUID | `extra_args={"replay-user-messages": None}` | `extraArgs: { 'replay-user-messages': null }` | 需要在流中获取用户消息 UUID |

### Python 示例

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

options = ClaudeAgentOptions(
    enable_file_checkpointing=True,
    permission_mode="acceptEdits",
    extra_args={"replay-user-messages": None}
)

async with ClaudeSDKClient(options) as client:
    await client.query("重构认证模块")
```

---

## 捕获检查点 UUID 和会话 ID

设置 `replay-user-messages` 选项后，响应流中的每条用户消息都有一个 UUID，用作检查点。

### 捕获策略

| 策略 | 描述 | 用例 |
|------|------|------|
| **第一条用户消息 UUID** | 回退会恢复所有文件到原始状态 | 大多数用例 |
| **每个用户消息 UUID** | 存储多个检查点以回退到中间状态 | 需要细粒度控制 |

### Python 示例

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, UserMessage, ResultMessage

checkpoint_id = None
session_id = None

async for message in client.receive_response():
    # 更新每个用户消息的检查点（保留最新的）
    if isinstance(message, UserMessage) and message.uuid:
        checkpoint_id = message.uuid

    # 从结果消息捕获会话 ID
    if isinstance(message, ResultMessage):
        session_id = message.session_id
```

---

## 回退文件

要在流完成后回退，请使用空提示恢复会话，并使用您的检查点 UUID 调用 `rewind_files()`（Python）或 `rewindFiles()`（TypeScript）。

### Python 示例

```python
async with ClaudeSDKClient(ClaudeAgentOptions(
    enable_file_checkpointing=True,
    resume=session_id
)) as client:
    await client.query("")  # 空提示以打开连接
    async for message in client.receive_response():
        await client.rewind_files(checkpoint_id)
        break
```

### CLI 回退

如果您捕获了会话 ID 和检查点 ID，您也可以从 CLI 回退：

```bash
claude --resume <session-id> --rewind-files <checkpoint-uuid>
```

---

## 常见模式

### 检查点前的危险操作

此模式仅保留最新的检查点 UUID，在每个代理轮次之前更新它。如果处理过程中出现问题，您可以立即回退到最后的安全状态并跳出循环。

```python
import asyncio
import os
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, UserMessage

async def main():
    options = ClaudeAgentOptions(
        enable_file_checkpointing=True,
        permission_mode="acceptEdits",
        extra_args={"replay-user-messages": None},
        env={**os.environ, "CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING": "1"}
    )

    safe_checkpoint = None

    async with ClaudeSDKClient(options) as client:
        await client.query("重构认证模块")

        async for message in client.receive_response():
            # 在每个代理轮次开始之前更新检查点
            # 这会覆盖以前的检查点。只保留最新的
            if isinstance(message, UserMessage) and message.uuid:
                safe_checkpoint = message.uuid

            # 根据您自己的逻辑决定何时回退
            # 例如：错误检测、验证失败或用户输入
            if your_revert_condition and safe_checkpoint:
                await client.rewind_files(safe_checkpoint)
                # 回退后退出循环，文件已恢复
                break

asyncio.run(main())
```

### 多个恢复点

如果 Claude 在多个轮次中进行更改，您可能想回退到特定点而不是一直回退。

```python
import asyncio
import os
from dataclasses import dataclass
from datetime import datetime
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, UserMessage, ResultMessage

# 存储检查点元数据以便更好地跟踪
@dataclass
class Checkpoint:
    id: str
    description: str
    timestamp: datetime

async def main():
    options = ClaudeAgentOptions(
        enable_file_checkpointing=True,
        permission_mode="acceptEdits",
        extra_args={"replay-user-messages": None},
        env={**os.environ, "CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING": "1"}
    )

    checkpoints = []
    session_id = None

    async with ClaudeSDKClient(options) as client:
        await client.query("重构认证模块")

        async for message in client.receive_response():
            if isinstance(message, UserMessage) and message.uuid:
                checkpoints.append(Checkpoint(
                    id=message.uuid,
                    description=f"第 {len(checkpoints) + 1} 轮之后",
                    timestamp=datetime.now()
                ))
            if isinstance(message, ResultMessage):
                session_id = message.session_id

    # 稍后：通过恢复会话回退到任何检查点
    if checkpoints and session_id:
        target = checkpoints[0]  # 选择任何检查点
        async with ClaudeSDKClient(ClaudeAgentOptions(
            enable_file_checkpointing=True,
            resume=session_id
        )) as client:
            await client.query("")  # 空提示以打开连接
            async for message in client.receive_response():
                await client.rewind_files(target.id)
                break
        print(f"回退到: {target.description}")

asyncio.run(main())
```

---

## 限制

文件检查点具有以下限制：

| 限制 | 描述 |
|------|------|
| **仅 Write/Edit/NotebookEdit 工具** | 通过 Bash 命令所做的更改不被跟踪 |
| **相同会话** | 检查点与创建它们的会话相关联 |
| **仅文件内容** | 创建、移动或删除目录不会通过回退撤销 |
| **本地文件** | 远程或网络文件不被跟踪 |

---

## 故障排除

### 检查点选项未被识别

如果 `enable_file_checkpointing` 或 `rewind_files()` 不可用，您可能使用的是较旧的 SDK 版本。

**解决方案：** 更新到最新的 SDK 版本

```bash
# Python
pip install --upgrade claude-agent-sdk

# TypeScript
npm install @anthropic-ai/claude-agent-sdk@latest
```

### 用户消息没有 UUID

如果 `message.uuid` 是 `undefined` 或缺失，您没有接收检查点 UUID。

**原因：** 未设置 `replay-user-messages` 选项。

**解决方案：** 将 `extra_args={"replay-user-messages": None}`（Python）或 `extraArgs: { 'replay-user-messages': null }`（TypeScript）添加到您的选项中。

### "No file checkpoint found for message" 错误

当指定的用户消息 UUID 的检查点数据不存在时，会发生此错误。

**常见原因：**
- 未设置 `CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING` 环境变量
- 在尝试恢复和回退之前，会话未正确完成

**解决方案：** 确保您已设置环境变量，然后使用示例中显示的模式：捕获第一条用户消息 UUID，完全完成会话，然后使用空提示恢复并调用 `rewind_files()` 一次。

### "ProcessTransport is not ready for writing" 错误

当您在完成响应迭代后调用 `rewind_files()` 时，会发生此错误。当循环完成时，与 CLI 进程的连接关闭。

**解决方案：** 使用空提示恢复会话，然后在新查询上调用回退：

```python
# 使用空提示恢复会话，然后回退
async with ClaudeSDKClient(ClaudeAgentOptions(
    enable_file_checkpointing=True,
    resume=session_id
)) as client:
    await client.query("")
    async for message in client.receive_response():
        await client.rewind_files(checkpoint_id)
        break
```

---

## 完整示例

### 交互式检查点演示

```python
import asyncio
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, UserMessage, ResultMessage

async def main():
    # 配置 SDK 以启用检查点
    # - enable_file_checkpointing: 跟踪文件更改以便回退
    # - permission_mode: 自动接受文件编辑而无需提示
    # - extra_args: 需要在流中接收用户消息 UUID
    options = ClaudeAgentOptions(
        enable_file_checkpointing=True,
        permission_mode="acceptEdits",
        extra_args={"replay-user-messages": None}
    )

    checkpoint_id = None  # 存储用户消息 UUID 以便回退
    session_id = None     # 存储会话 ID 以便恢复

    print("运行代理以向 utils.py 添加文档注释...\n")

    # 运行代理并从响应流捕获检查点数据
    async with ClaudeSDKClient(options) as client:
        await client.query("向 utils.py 添加文档注释")

        async for message in client.receive_response():
            # 捕获第一条用户消息 UUID - 这是我们的恢复点
            if isinstance(message, UserMessage) and message.uuid and not checkpoint_id:
                checkpoint_id = message.uuid
            # 捕获会话 ID 以便稍后恢复
            if isinstance(message, ResultMessage):
                session_id = message.session_id

    print("完成！打开 utils.py 查看添加的文档注释。\n")

    # 询问用户是否想回退更改
    if checkpoint_id and session_id:
        response = input("回退以删除文档注释？: ")

        if response.lower() == "y":
            # 使用空提示恢复会话，然后回退
            async with ClaudeSDKClient(ClaudeAgentOptions(
                enable_file_checkpointing=True,
                resume=session_id
            )) as client:
                await client.query("")  # 空提示打开连接
                async for message in client.receive_response():
                    await client.rewind_files(checkpoint_id)  # 恢复文件
                    break

            print("\n✓ 文件已恢复！打开 utils.py 验证文档注释已消失。")
        else:
            print("\n保留修改后的文件。")

asyncio.run(main())
```

---

## 相关资源

- [会话管理](../13-sessions/README.md) - 了解如何恢复会话，这是在流完成后回退所必需的
- [权限处理](../12-permissions/README.md) - 配置 Claude 可以使用哪些工具以及如何批准文件修改
- [钩子系统](../06-hooks/README.md) - 使用钩子控制文件操作

---

**最后更新**: 2026-01-27
