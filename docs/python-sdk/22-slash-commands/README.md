# 22. 斜杠命令 (Slash Commands)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/slash-commands
>
> 学习如何通过 SDK 使用斜杠命令来控制 Claude Code 会话

## 概述

斜杠命令提供了一种使用以 `/` 开头的特殊命令来控制 Claude Code 会话的方法。

---

## 内置斜杠命令

| 命令 | 功能 |
|------|------|
| `/compact` | 压缩对话历史 |
| `/clear` | 清除对话，开始新会话 |
| `/help` | 获取帮助信息 |

### /compact - 压缩对话历史

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="/compact",
    options=ClaudeAgentOptions(max_turns=1)
):
    if message.type == "system" and message.subtype == "compact_boundary":
        print("压缩完成")
```

### /clear - 清除对话

```python
async for message in query(
    prompt="/clear",
    options=ClaudeAgentOptions(max_turns=1)
):
    if message.type == "system" and message.subtype == "init":
        print("对话已清除，新会话已启动")
```

---

## 创建自定义斜杠命令

### 文件位置

| 位置 | 路径 | 用途 |
|------|------|------|
| 项目命令 | `.claude/commands/` | 仅在当前项目 |
| 个人命令 | `~/.claude/commands/` | 所有项目 |

### 文件格式

每个命令是一个 markdown 文件：

```markdown
---
description: 命令描述
allowed-tools: Read, Grep, Glob
---

命令的具体指令在这里。
```

### 示例：代码审查命令

创建 `.claude/commands/code-review.md`：

```markdown
---
allowed-tools: Read, Grep, Glob
description: 综合代码审查
---

## 审查检查清单

审查代码的以下方面：
1. 代码质量和可读性
2. 安全漏洞
3. 性能影响
4. 测试覆盖率
5. 文档完整性
```

通过 SDK 使用：

```python
async for message in query(
    prompt="/code-review",
    options=ClaudeAgentOptions(max_turns=3)
):
    print(message)
```

---

## 参数和占位符

自定义命令支持动态参数：

```markdown
---
argument-hint: [issue-number] [priority]
description: 修复 GitHub 问题
---

修复 issue #$1，优先级 $2。
```

使用：

```python
async for message in query(
    prompt="/fix-issue 123 high",
    options=ClaudeAgentOptions(max_turns=5)
):
    print(message)
```

---

## 相关资源

- [子代理](../21-subagents/README.md) - 类似的配置方式
- [Python SDK 参考](../README.md) - 完整 API 文档

**最后更新**: 2026-01-27
