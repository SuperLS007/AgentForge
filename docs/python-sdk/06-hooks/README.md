# 06. 钩子系统 (Hooks)

钩子允许在执行生命周期中插入自定义逻辑。

> 有关使用钩子的综合指南、示例和常见模式，请参阅 Hooks 指南。

---

## 目录

1. [钩子类型概述](#钩子类型概述)
2. [HookEvent](#hookevent)
3. [HookCallback](#hookcallback)
4. [HookContext](#hookcontext)
5. [HookMatcher](#hookmatcher)
6. [钩子输入类型](#钩子输入类型)
7. [钩子输出类型](#钩子输出类型)
8. [使用示例](#使用示例)

---

## 钩子类型概述

由于设置限制，Python SDK 不支持 SessionStart、SessionEnd 和 Notification 钩子。

### 支持的钩子事件

| 事件 | 触发时机 |
|------|----------|
| `PreToolUse` | 工具执行前调用 |
| `PostToolUse` | 工具执行后调用 |
| `UserPromptSubmit` | 用户提交提示时调用 |
| `Stop` | 停止执行时调用 |
| `SubagentStop` | 子代理停止时调用 |
| `PreCompact` | 消息压缩前调用 |

---

## HookEvent

支持的钩子事件类型。

```python
HookEvent = Literal[
    "PreToolUse",      # 工具执行前调用
    "PostToolUse",     # 工具执行后调用
    "UserPromptSubmit", # 用户提交提示时调用
    "Stop",            # 停止执行时调用
    "SubagentStop",    # 子代理停止时调用
    "PreCompact"       # 消息压缩前调用
]
```

---

## HookCallback

钩子回调函数的类型定义。

```python
HookCallback = Callable[
    [dict[str, Any], str | None, HookContext],
    Awaitable[dict[str, Any]]
]
```

### 参数

- `input_data`: 钩子特定的输入数据
- `tool_use_id`: 可选的工具使用标识符（用于工具相关钩子）
- `context`: 带有附加信息的钩子上下文

### 返回值

返回一个字典，可能包含：
- `decision`: `"block"` 阻止操作
- `systemMessage`: 要添加到转录的系统消息
- `hookSpecificOutput`: 钩子特定的输出数据

---

## HookContext

传递给钩子回调的上下文信息。

```python
@dataclass
class HookContext:
    signal: Any | None = None  # 未来：中止信号支持
```

---

## HookMatcher

将钩子匹配到特定事件或工具的配置。

```python
@dataclass
class HookMatcher:
    matcher: str | None = None        # 要匹配的工具名称或模式（如 "Bash", "Write|Edit"）
    hooks: list[HookCallback] = field(default_factory=list)  # 要执行的回调列表
    timeout: float | None = None        # 此匹配器中所有钩子的超时时间（秒，默认 60）
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `matcher` | `str \| None` | 工具名称或模式 |
| `hooks` | `list[HookCallback]` | 回调列表 |
| `timeout` | `float \| None` | 超时时间（秒） |

---

## 钩子输入类型

### HookInput

所有钩子输入类型的联合类型。实际类型取决于 `hook_event_name` 字段。

```python
HookInput = (
    PreToolUseHookInput
    | PostToolUseHookInput
    | UserPromptSubmitHookInput
    | StopHookInput
    | SubagentStopHookInput
    | PreCompactHookInput
)
```

### BaseHookInput

所有钩子输入类型中存在的基本字段。

```python
class BaseHookInput(TypedDict):
    session_id: str
    transcript_path: str
    cwd: str
    permission_mode: NotRequired[str]
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `session_id` | `str` | 当前会话标识符 |
| `transcript_path` | `str` | 会话转录文件路径 |
| `cwd` | `str` | 当前工作目录 |
| `permission_mode` | `str` (可选) | 当前权限模式 |

### PreToolUseHookInput

`PreToolUse` 钩子事件的输入数据。

```python
class PreToolUseHookInput(BaseHookInput):
    hook_event_name: Literal["PreToolUse"]
    tool_name: str
    tool_input: dict[str, Any]
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `hook_event_name` | `Literal["PreToolUse"]` | 始终为 "PreToolUse" |
| `tool_name` | `str` | 即将执行的工具名称 |
| `tool_input` | `dict[str, Any]` | 工具的输入参数 |

### PostToolUseHookInput

`PostToolUse` 钩子事件的输入数据。

```python
class PostToolUseHookInput(BaseHookInput):
    hook_event_name: Literal["PostToolUse"]
    tool_name: str
    tool_input: dict[str, Any]
    tool_response: Any
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `hook_event_name` | `Literal["PostToolUse"]` | 始终为 "PostToolUse" |
| `tool_name` | `str` | 已执行的工具名称 |
| `tool_input` | `dict[str, Any]` | 使用的输入参数 |
| `tool_response` | `Any` | 工具执行的响应 |

### UserPromptSubmitHookInput

`UserPromptSubmit` 钩子事件的输入数据。

```python
class UserPromptSubmitHookInput(BaseHookInput):
    hook_event_name: Literal["UserPromptSubmit"]
    prompt: str
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `hook_event_name` | `Literal["UserPromptSubmit"]` | 始终为 "UserPromptSubmit" |
| `prompt` | `str` | 用户提交的提示 |

### StopHookInput

`Stop` 钩子事件的输入数据。

```python
class StopHookInput(BaseHookInput):
    hook_event_name: Literal["Stop"]
    stop_hook_active: bool
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `hook_event_name` | `Literal["Stop"]` | 始终为 "Stop" |
| `stop_hook_active` | `bool` | 停止钩子是否活动 |

### SubagentStopHookInput

`SubagentStop` 钩子事件的输入数据。

```python
class SubagentStopHookInput(BaseHookInput):
    hook_event_name: Literal["SubagentStop"]
    stop_hook_active: bool
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `hook_event_name` | `Literal["SubagentStop"]` | 始终为 "SubagentStop" |
| `stop_hook_active` | `bool` | 停止钩子是否活动 |

### PreCompactHookInput

`PreCompact` 钩子事件的输入数据。

```python
class PreCompactHookInput(BaseHookInput):
    hook_event_name: Literal["PreCompact"]
    trigger: Literal["manual", "auto"]
    custom_instructions: str | None
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `hook_event_name` | `Literal["PreCompact"]` | 始终为 "PreCompact" |
| `trigger` | `Literal["manual", "auto"]` | 触发压缩的内容 |
| `custom_instructions` | `str \| None` | 压缩的自定义指令 |

---

## 钩子输出类型

### HookJSONOutput

钩子回调返回值的联合类型。

```python
HookJSONOutput = AsyncHookJSONOutput | SyncHookJSONOutput
```

### SyncHookJSONOutput

带有控制和决策字段的同步钩子输出。

```python
class SyncHookJSONOutput(TypedDict):
    # 控制字段
    continue_: NotRequired[bool]      # 是否继续（默认 True）
    suppressOutput: NotRequired[bool] # 隐藏标准输出
    stopReason: NotRequired[str]      # continue 为 False 时的消息

    # 决策字段
    decision: NotRequired[Literal["block"]]
    systemMessage: NotRequired[str]   # 给用户的警告消息
    reason: NotRequired[str]          # 给 Claude 的反馈

    # 钩子特定输出
    hookSpecificOutput: NotRequired[dict[str, Any]]
```

> 在 Python 代码中使用 `continue_`（带下划线）。它会在发送到 CLI 时自动转换为 `continue`。

### AsyncHookJSONOutput

延迟钩子执行的异步钩子输出。

```python
class AsyncHookJSONOutput(TypedDict):
    async_: Literal[True]             # 设置为 True 延迟执行
    asyncTimeout: NotRequired[int]    # 超时时间（毫秒）
```

> 在 Python 代码中使用 `async_`（带下划线）。它会在发送到 CLI 时自动转换为 `async`。

---

## 使用示例

### 基础钩子示例

此示例注册两个钩子：一个阻止危险的 bash 命令（如 `rm -rf /`），另一个记录所有工具使用以进行审计。安全钩子仅对 Bash 命令运行（通过 `matcher`），而日志钩子对所有工具运行。

```python
from claude_agent_sdk import query, ClaudeAgentOptions, HookMatcher, HookContext
from typing import Any

async def validate_bash_command(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: HookContext
) -> dict[str, Any]:
    """验证并可能阻止危险的 bash 命令"""
    if input_data['tool_name'] == 'Bash':
        command = input_data['tool_input'].get('command', '')
        if 'rm -rf /' in command:
            return {
                'hookSpecificOutput': {
                    'hookEventName': 'PreToolUse',
                    'permissionDecision': 'deny',
                    'permissionDecisionReason': '危险命令已阻止'
                }
            }
    return {}

async def log_tool_use(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: HookContext
) -> dict[str, Any]:
    """记录所有工具使用以进行审计"""
    print(f"使用工具: {input_data.get('tool_name')}")
    return {}

options = ClaudeAgentOptions(
    hooks={
        'PreToolUse': [
            HookMatcher(matcher='Bash', hooks=[validate_bash_command], timeout=120),
            HookMatcher(hooks=[log_tool_use])  # 应用于所有工具
        ],
        'PostToolUse': [
            HookMatcher(hooks=[log_tool_use])
        ]
    }
)

async for message in query(
    prompt="分析此代码库",
    options=options
):
    print(message)
```

### 使用 ClaudeSDKClient 的钩子

```python
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    HookMatcher,
    HookContext
)
import asyncio
from typing import Any

async def pre_tool_logger(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: HookContext
) -> dict[str, Any]:
    """在执行前记录所有工具使用"""
    tool_name = input_data.get('tool_name', 'unknown')
    print(f"[PRE-TOOL] 即将使用: {tool_name}")

    # 可以在此修改或阻止工具执行
    if tool_name == "Bash" and "rm -rf" in str(input_data.get('tool_input', {})):
        return {
            'hookSpecificOutput': {
                'hookEventName': 'PreToolUse',
                'permissionDecision': 'deny',
                'permissionDecisionReason': '危险命令已阻止'
            }
        }
    return {}

async def post_tool_logger(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: HookContext
) -> dict[str, Any]:
    """在执行后记录结果"""
    tool_name = input_data.get('tool_name', 'unknown')
    print(f"[POST-TOOL] 完成: {tool_name}")
    return {}

async def user_prompt_modifier(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: HookContext
) -> dict[str, Any]:
    """向用户提示添加上下文"""
    original_prompt = input_data.get('prompt', '')

    # 向所有提示添加时间戳
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return {
        'hookSpecificOutput': {
            'hookEventName': 'UserPromptSubmit',
            'updatedPrompt': f"[{timestamp}] {original_prompt}"
        }
    }

async def main():
    options = ClaudeAgentOptions(
        hooks={
            'PreToolUse': [
                HookMatcher(hooks=[pre_tool_logger]),
                HookMatcher(matcher='Bash', hooks=[pre_tool_logger])
            ],
            'PostToolUse': [
                HookMatcher(hooks=[post_tool_logger])
            ],
            'UserPromptSubmit': [
                HookMatcher(hooks=[user_prompt_modifier])
            ]
        },
        allowed_tools=["Read", "Write", "Bash"]
    )

    async with ClaudeSDKClient(options=options) as client:
        await client.query("列出当前目录中的文件")

        async for message in client.receive_response():
            # 钩子将自动记录工具使用
            pass

asyncio.run(main())
```

### 钩子生命周期

```
用户输入
    │
    ▼
┌─────────────────────────────────────────┐
│  UserPromptSubmit Hook                  │
│  - 修改/验证用户输入                     │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  PreToolUse Hook                        │
│  - 工具执行前调用                        │
│  - 可以修改参数或阻止执行                │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  工具执行                                │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  PostToolUse Hook                       │
│  - 工具执行后调用                        │
│  - 处理结果/记录/缓存                    │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  PreCompact Hook (可选)                 │
│  - 消息压缩前调用                        │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  Stop/SubagentStop Hook (可选)          │
│  - 执行停止时调用                        │
└─────────────────────────────────────────┘
```
