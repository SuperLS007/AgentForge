# 23. Agent Skills (代理技能)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/skills
>
> 使用 Claude 代理 SDK 中的代理技能扩展 Claude 的专业功能

## 概述

代理技能使用专业功能扩展 Claude，Claude 会在相关时自主调用这些功能。

### 核心概念

| 概念 | 描述 |
|------|------|
| **定义** | 在 `.claude/skills/` 中创建为 `SKILL.md` 文件 |
| **加载** | 通过 `setting_sources` 从文件系统加载 |
| **自动发现** | Claude 根据任务的 `description` 自主调用 |
| **工具启用** | 在 `allowed_tools` 中包含 `"Skill"` |

### 与子代理的区别

| 特性 | Skills | 子代理 |
|------|--------|--------|
| 定义方式 | 文件系统工件 | 编程配置 |
| 自动发现 | 是 | 否 |

---

## 在 SDK 中使用技能

### 配置要求

1. 包含 `"Skill"` 在 `allowed_tools` 中
2. 配置 `setting_sources` 以从文件系统加载

```python
from claude_agent_sdk import query, ClaudeAgentOptions

options = ClaudeAgentOptions(
    cwd="/path/to/project",  # 包含 .claude/skills/ 的目录
    setting_sources=["user", "project"],  # 从文件系统加载技能
    allowed_tools=["Skill", "Read", "Write", "Bash"]  # 启用 Skill 工具
)

async for message in query(
    prompt="处理这个 PDF 文档",
    options=options
):
    print(message)
```

---

## 技能位置

| 位置 | 路径 | 加载条件 |
|------|------|----------|
| 项目技能 | `.claude/skills/` | `setting_sources` 包含 `"project"` |
| 用户技能 | `~/.claude/skills/` | `setting_sources` 包含 `"user"` |

---

## SKILL.md 文件结构

```
.claude/skills/my-skill/
└── SKILL.md              # 核心指令 (必需)
    ├── scripts/              # 可执行脚本
    ├── references/           # 参考文档
    └── assets/               # 模板和二进制文件
```

### 示例 SKILL.md

```yaml
---
name: my-skill
description: 处理 PDF 文档提取和转换
allowed-tools: ["Read", "Write", "Bash"]
max_rounds: 5
---

# PDF 处理技能

## 概述
此技能处理 PDF 文档的提取和转换任务。

## 指令
1. 识别 PDF 文件类型
2. 提取文本内容
3. 转换为目标格式
```

---

## 故障排除

### 找不到技能

**检查 setting_sources 配置：**

```python
# 错误 - 不会加载技能
options = ClaudeAgentOptions(allowed_tools=["Skill"])

# 正确
options = ClaudeAgentOptions(
    setting_sources=["user", "project"],  # 必需
    allowed_tools=["Skill"]
)
```

**检查工作目录：**

```python
# 确保 cwd 指向包含 .claude/skills/ 的目录
options = ClaudeAgentOptions(
    cwd="/path/to/project",  # 必须包含 .claude/skills/
    setting_sources=["user", "project"],
    allowed_tools=["Skill"]
)
```

---

## 相关资源

- [子代理](../21-subagents/README.md) - 编程定义的专门化 AI
- [斜杠命令](../22-slash-commands/README.md) - 用户调用的命令
- [Python SDK 参考](../README.md) - 完整 API 文档

**最后更新**: 2026-01-27
