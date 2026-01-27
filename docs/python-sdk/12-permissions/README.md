# 12. 权限处理 (Permissions)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/permissions
>
> 在 Claude Agent SDK 中控制工具使用和权限

## 目录

1. [概述](#概述)
2. [权限流程图](#权限流程图)
3. [权限模式](#权限模式)
4. [canUseTool 回调](#canusetool-回调)
5. [处理 AskUserQuestion 工具](#处理-askuserquestion-工具)
6. [实现示例](#实现示例)

---

## 概述

Claude Agent SDK 提供强大的权限控制，允许您管理 Claude 在应用程序中如何使用工具。

### 四种权限控制方式

| 方式 | 描述 | 用例 |
|------|------|------|
| **权限模式** | 影响所有工具的全局权限行为设置 | 设置整体权限行为 |
| **canUseTool 回调** | 运行时权限处理程序 | 动态批准，提示用户获得权限 |
| **钩子** | 对每个工具执行进行细粒度控制 | 对所有工具执行的编程控制 |
| **权限规则** | 具有集成 bash 命令解析的声明式规则 | 具有智能 bash 命令解析的静态策略 |

---

## 权限流程图

**处理顺序：** PreToolUse Hook → 拒绝规则 → 允许规则 → 询问规则 → 权限模式检查 → canUseTool 回调 → PostToolUse Hook

```
┌─────────────────────────────────────────────────────────────┐
│                    权限流程图                                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  工具调用请求                                                │
│      │                                                      │
│      ▼                                                      │
│  ┌──────────────┐                                          │
│  │ PreToolUse   │ ← 钩子可以允许、拒绝、询问或继续             │
│  │ Hook         │                                          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 拒绝规则      │ ← 检查拒绝规则                            │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 允许规则      │ ← 检查允许规则                            │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 询问规则      │ ← 检查询问规则                            │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 权限模式      │ ← 评估权限模式                            │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ canUseTool   │ ← 处理剩余情况                            │
│  │ 回调         │                                          │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  ┌──────────────┐                                          │
│  │ PostToolUse  │                                          │
│  │ Hook         │                                          │
│  └──────────────┘                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 权限评估优先级

1. **钩子首先执行** - 可以允许、拒绝、询问或继续
2. **检查拒绝规则** - 无论模式如何都阻止工具
3. **检查允许规则** - 如果匹配则允许工具
4. **检查询问规则** - 如果匹配则提示获得权限
5. **评估权限模式**：
   - `bypassPermissions` 模式 - 如果活跃，允许所有剩余工具
   - 其他模式 - 延迟到 `canUseTool` 回调
6. **`canUseTool` 回调** - 处理剩余情况

---

## 权限模式

权限模式提供对 Claude 如何使用工具的全局控制。您可以在调用 `query()` 时设置权限模式，或在流式会话期间动态更改它。

### 可用模式

| 模式 | 描述 | 工具行为 |
|------|------|----------|
| `default` | 标准权限行为 | 应用正常权限检查 |
| `plan` | 规划模式 - 无执行 | Claude 只能使用只读工具（SDK 中目前不支持） |
| `acceptEdits` | 自动接受文件编辑 | 文件编辑和文件系统操作自动批准 |
| `bypassPermissions` | 绕过所有权限检查 | 所有工具无需权限提示即可运行（谨慎使用） |

### acceptEdits 模式

在接受编辑模式中：

- 所有文件编辑自动批准
- 文件系统操作（mkdir、touch、rm 等）自动批准
- 其他工具仍需要正常权限
- 当您信任 Claude 的编辑时加快开发速度
- 适用于快速原型设计和迭代

**自动批准的操作：**
- 文件编辑（Edit、Write 工具）
- Bash 文件系统命令（mkdir、touch、rm、mv、cp）
- 文件创建和删除

### bypassPermissions 模式

**⚠️ 谨慎使用**

在绕过权限模式中：

- **所有工具使用自动批准**
- 不出现权限提示
- 钩子仍然执行（仍然可以阻止操作）
- Claude 具有完整的系统访问权限
- 仅建议在受控环境中使用

### 设置权限模式

#### 初始配置

```python
from claude_agent_sdk import query, ClaudeAgentOptions

result = await query(
    prompt="帮助我重构这个代码",
    options=ClaudeAgentOptions(
        permission_mode='default'  # 标准权限模式
    )
)
```

#### 动态模式更改（流式输入）

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async def stream_input():
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": "让我们从默认权限开始"
        }
    }

    # 稍后在对话中...
    yield {
        "type": "user",
        "message": {
            "role": "user",
            "content": "现在让我们加快开发速度"
        }
    }

q = query(
    prompt=stream_input(),
    options=ClaudeAgentOptions(
        permission_mode='default'  # 以默认模式启动
    )
)

# 动态更改模式
await q.set_permission_mode('acceptEdits')

# 处理消息
async for message in q:
    print(message)
```

### 最佳实践

1. **使用默认模式** 进行受控执行，进行正常权限检查
2. **使用 acceptEdits 模式** 在处理隔离文件或目录时
3. **避免 bypassPermissions** 在生产环境或具有敏感数据的系统上
4. **将模式与钩子结合** 以进行细粒度控制
5. **根据任务进度和信心动态切换模式**

---

## canUseTool 回调

`canUseTool` 回调在调用 `query` 函数时作为选项传递。它接收工具名称和输入参数，必须返回一个决定 - 允许或拒绝。

### 回调签名

```python
async def can_use_tool(
    tool_name: str,
    input: dict[str, Any]
) -> dict[str, Any]
```

### 返回值格式

```python
# 允许工具使用
return {
    "behavior": "allow",
    "updatedInput": input  # 可选：修改输入参数
}

# 拒绝工具使用
return {
    "behavior": "deny",
    "message": "用户拒绝此工具的权限"
}
```

---

## 处理 AskUserQuestion 工具

`AskUserQuestion` 工具允许 Claude 在对话期间向用户提出澄清问题。当调用此工具时，您的 `canUseTool` 回调接收问题并必须返回用户的答案。

### 输入结构

当使用 `toolName: "AskUserQuestion"` 调用 `canUseTool` 时，输入包含：

```python
{
    "questions": [
        {
            "question": "我们应该使用哪个数据库？",
            "header": "Database",
            "options": [
                {
                    "label": "PostgreSQL",
                    "description": "关系型、ACID 兼容"
                },
                {
                    "label": "MongoDB",
                    "description": "基于文档、灵活的架构"
                }
            ],
            "multiSelect": False
        },
        {
            "question": "我们应该启用哪些功能？",
            "header": "Features",
            "options": [
                {
                    "label": "Authentication",
                    "description": "用户登录和会话"
                },
                {
                    "label": "Logging",
                    "description": "请求和错误日志"
                },
                {
                    "label": "Caching",
                    "description": "基于 Redis 的响应缓存"
                }
            ],
            "multiSelect": True
        }
    ]
}
```

### 返回答案

在 `updatedInput.answers` 中返回答案，作为将问题文本映射到所选选项标签的记录：

```python
return {
    "behavior": "allow",
    "updatedInput": {
        "questions": input.questions,  # 传递原始问题
        "answers": {
            "我们应该使用哪个数据库？": "PostgreSQL",
            "我们应该启用哪些功能？": "Authentication, Caching"
        }
    }
}
```

**注意：** 多选答案是逗号分隔的字符串（例如，`"Authentication, Caching"`）。

---

## 实现示例

### 交互式工具批准

```python
from claude_agent_sdk import query, ClaudeAgentOptions
import asyncio

async def prompt_for_tool_approval(tool_name: str, input: dict):
    """交互式工具批准提示"""
    print("\n🔧 工具请求:")
    print(f"   工具: {tool_name}")

    # 显示工具参数
    if input and len(input) > 0:
        print("   参数:")
        for key, value in input.items():
            display_value = value
            if isinstance(value, str) and len(value) > 100:
                display_value = value[:100] + "..."
            elif isinstance(value, dict):
                display_value = str(value)
            print(f"     {key}: {display_value}")

    # 获取用户批准（用您的 UI 逻辑替换）
    approved = await get_user_approval()

    if approved:
        print("   ✅ 已批准\n")
        return {
            "behavior": "allow",
            "updatedInput": input
        }
    else:
        print("   ❌ 已拒绝\n")
        return {
            "behavior": "deny",
            "message": "用户拒绝此工具的权限"
        }

# 使用权限回调
async for message in query(
    prompt="帮助我分析这个代码库",
    options=ClaudeAgentOptions(
        can_use_tool=prompt_for_tool_approval
    )
):
    print(message)
```

### 处理用户问题

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async def handle_user_questions(tool_name: str, input: dict):
    """处理 Claude 向用户提出的问题"""
    if tool_name == "AskUserQuestion":
        questions = input.get("questions", [])

        answers = {}
        for q in questions:
            print(f"\n{q.get('header', '')}: {q.get('question', '')}")

            options = q.get("options", [])
            multi_select = q.get("multiSelect", False)

            for i, opt in enumerate(options):
                print(f"  {i + 1}. {opt.get('label', '')} - {opt.get('description', '')}")

            # 获取用户选择
            if multi_select:
                selection = input("输入选项编号（逗号分隔）: ")
                indices = [int(x.strip()) - 1 for x in selection.split(",")]
                selected = [options[i]["label"] for i in indices if 0 <= i < len(options)]
                answers[q["question"]] = ", ".join(selected)
            else:
                selection = int(input("输入选项编号: ")) - 1
                if 0 <= selection < len(options):
                    answers[q["question"]] = options[selection]["label"]

        return {
            "behavior": "allow",
            "updatedInput": {
                "questions": questions,
                "answers": answers
            }
        }

    # 其他工具的默认行为
    return {"behavior": "allow", "updatedInput": input}

async for message in query(
    prompt="帮我设置一个 Web 应用",
    options=ClaudeAgentOptions(
        can_use_tool=handle_user_questions
    )
):
    print(message)
```

### 组合权限模式和回调

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async def smart_permission_handler(tool_name: str, input: dict):
    """智能权限处理：只读工具自动批准，其他工具询问"""
    read_only_tools = ["Read", "Glob", "Grep"]

    if tool_name in read_only_tools:
        return {
            "behavior": "allow",
            "updatedInput": input
        }

    # 对于其他工具，询问用户
    print(f"\n是否允许使用 {tool_name}? (y/n): ", end="")
    # 这里应该是实际的输入获取逻辑
    return {"behavior": "allow", "updatedInput": input}

async for message in query(
    prompt="分析这个项目",
    options=ClaudeAgentOptions(
        permission_mode="acceptEdits",  # 自动接受文件编辑
        can_use_tool=smart_permission_handler
    )
):
    print(message)
```

---

## 相关资源

- [钩子系统](../06-hooks/README.md) - 了解如何实现钩子以对工具执行进行细粒度控制
- [会话管理](../13-sessions/README.md) - 了解如何管理持久会话
- [流式输入](../11-streaming-input/README.md) - 了解输入模式

---

**最后更新**: 2026-01-27
