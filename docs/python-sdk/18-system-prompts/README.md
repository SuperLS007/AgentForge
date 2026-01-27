# 18. 修改系统提示词 (Modifying System Prompts)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/modifying-system-prompts
>
> 学习如何通过三种方法修改系统提示词来自定义 Claude 的行为

## 目录

1. [概述](#概述)
2. [方法1：CLAUDE.md 文件](#方法1claudemd-文件)
3. [方法2：输出样式](#方法2输出样式)
4. [方法3：带 append 的 systemPrompt](#方法3带-append-的-systemprompt)
5. [方法4：自定义 systemPrompt](#方法4自定义-systemprompt)
6. [方法对比](#方法对比)
7. [使用场景](#使用场景)

---

## 概述

系统提示词定义了 Claude 的行为、能力和响应风格。Claude Agent SDK 提供了四种自定义系统提示词的方法：

1. **CLAUDE.md 文件** - 持久的、基于文件的配置
2. **输出样式** - 保存为文件的配置
3. **带 append 的 systemPrompt** - 添加到 Claude Code 预设
4. **自定义 systemPrompt** - 完全自定义的提示词

### 默认行为

Agent SDK 默认使用**空系统提示词**以获得最大灵活性。要使用 Claude Code 的系统提示词（工具指令、代码指南等），请指定 `system_prompt="claude_code"`。

---

## 方法1：CLAUDE.md 文件

CLAUDE.md 文件提供项目特定的上下文和指令，当 Agent SDK 在目录中运行时会自动读取。

### 位置和发现

| 级别 | 位置 | 用途 |
|------|------|------|
| 项目级 | 工作目录中的 `CLAUDE.md` 或 `.claude/CLAUDE.md` | 项目特定指令 |
| 用户级 | `~/.claude/CLAUDE.md` | 所有项目的全局指令 |

**重要：** SDK 只有在您明确配置 `setting_sources=["project"]` 时才会读取 CLAUDE.md 文件。

### 内容格式

CLAUDE.md 文件使用纯 markdown，可以包含：

- 编码指南和标准
- 项目特定上下文
- 常用命令或工作流程
- API 约定
- 测试要求

### 示例 CLAUDE.md

```markdown
# 项目记忆

## 编码标准

- 所有 API 端点都应该使用 async/await 模式
- 提交前运行 `npm run lint:fix`
- 数据库迁移在 `migrations/` 目录中

## 项目结构

- `src/` - 源代码
- `tests/` - 测试文件
- `docs/` - 文档

## 常用命令

```bash
# 运行测试
npm test

# 构建项目
npm run build

# 启动开发服务器
npm run dev
```
```

### 配置加载

```python
from claude_agent_sdk import query, ClaudeAgentOptions

options = ClaudeAgentOptions(
    setting_sources=["project"],  # 加载项目级 CLAUDE.md
    cwd="/path/to/project"
)
```

---

## 方法2：输出样式

输出样式是修改 Claude 系统提示词的保存配置。它们存储为 markdown 文件，可以在会话和项目之间重复使用。

### 激活输出样式

- **CLI**：`/output-style [style-name]`
- **设置**：`.claude/settings.local.json`
- **创建新的**：`/output-style:new [description]`

### SDK 用户注意

当您在选项中包含 `setting_sources=["user"]` 或 `setting_sources=["project"]` 时，输出样式会被加载。

---

## 方法3：带 append 的 systemPrompt

您可以使用 Claude Code 预设和 `append` 属性来添加您的自定义指令，同时保留所有内置功能。

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

options = ClaudeAgentOptions(
    system_prompt={
        "type": "preset",
        "preset": "claude_code",
        "append": "额外添加：使用中文回复所有消息"
    }
)

async for message in query("你好", options=options):
    print(message)
```

---

## 方法4：自定义 systemPrompt

您可以提供自定义字符串作为 `systemPrompt`，用您自己的指令完全替换默认设置。

### Python 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

options = ClaudeAgentOptions(
    system_prompt="你是一个专业的 Python 开发者助手。"
)

async for message in query("帮助我写一个函数", options=options):
    print(message)
```

---

## 方法对比

| 功能 | CLAUDE.md | 输出样式 | 带 append 的 systemPrompt | 自定义 systemPrompt |
|------|-----------|----------|-------------------------|-------------------|
| **持久性** | 每个项目文件 | 保存为文件 | 仅会话 | 仅会话 |
| **可重用性** | 每个项目 | 跨项目 | 代码重复 | 代码重复 |
| **管理** | 在文件系统上 | CLI + 文件 | 在代码中 | 在代码中 |
| **默认工具** | 保留 | 保留 | 保留 | 丢失（除非包含） |
| **内置安全性** | 维护 | 维护 | 维护 | 必须添加 |
| **环境上下文** | 自动 | 自动 | 自动 | 必须提供 |
| **自定义级别** | 仅添加 | 替换默认 | 仅添加 | 完全控制 |
| **版本控制** | 与项目一起 | 是 | 与代码一起 | 与代码一起 |
| **范围** | 项目特定 | 用户或项目 | 代码会话 | 代码会话 |

---

## 使用场景

### CLAUDE.md

**最适合：**
- 项目特定的编码标准和约定
- 记录项目结构和架构
- 列出常用命令（构建、测试、部署）
- 应该进行版本控制的团队共享上下文

**示例：**
- "所有 API 端点都应该使用 async/await 模式"
- "提交前运行 `npm run lint:fix`"
- "数据库迁移在 `migrations/` 目录中"

### 输出样式

**最适合：**
- 跨会话的持久行为更改
- 团队共享配置
- 专门的助手（代码审查员、数据科学家、DevOps）

**示例：**
- 创建专门的 SQL 优化助手
- 构建专注于安全的代码审查员
- 开发具有特定教学法的教学助手

### 带 append 的 systemPrompt

**最适合：**
- 添加特定的编码标准或偏好
- 自定义输出格式
- 添加领域特定知识
- 在不丢失工具指令的情况下增强默认行为

### 自定义 systemPrompt

**最适合：**
- 完全控制 Claude 的行为
- 专门的单会话任务
- 测试新的提示词策略
- 不需要默认工具的情况
- 构建具有独特行为的专门代理

---

## 组合方法

您可以组合这些方法以获得最大的灵活性：

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 组合 CLAUDE.md（项目上下文）+ 输出样式 + append
options = ClaudeAgentOptions(
    setting_sources=["project"],  # 加载 CLAUDE.md
    system_prompt={
        "type": "preset",
        "preset": "claude_code",
        "append": "使用中文回复"
    }
)
```

---

## 相关资源

- [权限处理](../12-permissions/README.md) - 配置工具权限
- [会话管理](../13-sessions/README.md) - 了解会话管理

---

**最后更新**: 2026-01-27
