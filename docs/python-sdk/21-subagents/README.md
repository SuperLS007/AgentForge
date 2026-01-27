# 21. 子代理 (Subagents)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/subagents
>
> 在 Claude Agent SDK 中使用子代理

## 概述

子代理是由主代理编排的专门化 AI，具有独立上下文和工具。

### 好处

| 好处 | 描述 |
|------|------|
| **上下文管理** | 独立上下文防止信息过载 |
| **并行化** | 多个子代理可并发运行 |
| **专门化指令** | 每个子代理有定制的系统提示 |
| **工具限制** | 可限制为特定工具 |

---

## 创建子代理

### 编程定义（推荐）

```python
from claude_agent_sdk import query, ClaudeAgentOptions

options = ClaudeAgentOptions(
    agents={
        'code-reviewer': {
            'description': '专家代码审查专家。用于质量、安全和可维护性审查。',
            'prompt': '您是代码审查专家，具有安全、性能和最佳实践方面的专业知识。',
            'allowed_tools': ['Read', 'Grep', 'Glob'],
            'model': 'sonnet'
        },
        'test-runner': {
            'description': '运行和分析测试套件',
            'prompt': '您是测试执行专家。运行测试并提供清晰的结果分析。',
            'allowed_tools': ['Bash', 'Read', 'Grep']
        }
    }
)

async for message in query("审查身份验证模块", options=options):
    print(message)
```

### AgentDefinition 配置

| 字段 | 类型 | 必需 | 描述 |
|------|------|------|------|
| `description` | `str` | 是 | 何时使用此代理 |
| `prompt` | `str` | 是 | 代理的系统提示 |
| `allowed_tools` | `list[str]` | 否 | 允许的工具列表 |
| `model` | `str` | 否 | 模型覆盖 |

---

## 工具限制

### 只读代理（分析、审查）

```python
agents={
    'code-analyzer': {
        'description': '静态代码分析和架构审查',
        'prompt': '分析代码结构，识别模式，并建议改进而不进行更改。',
        'allowed_tools': ['Read', 'Grep', 'Glob']
    }
}
```

### 常见工具组合

| 类型 | 工具组合 |
|------|----------|
| 只读代理 | `['Read', 'Grep', 'Glob']` |
| 测试执行 | `['Bash', 'Read', 'Grep']` |
| 代码修改 | `['Read', 'Edit', 'Write', 'Grep', 'Glob']` |

---

## 相关资源

- [自定义工具](../20-custom-tools/README.md) - 创建自定义工具
- [斜杠命令](../22-slash-commands/README.md) - 自定义命令

**最后更新**: 2026-01-27
