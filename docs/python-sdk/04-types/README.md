# 04. 类型定义

Python SDK 中的所有核心类型定义。

---

## 目录

1. [SdkMcpTool](#sdkmcptool)
2. [ClaudeAgentOptions](#claudeagentoptions)
3. [OutputFormat](#outputformat)
4. [SystemPromptPreset](#systempromptpreset)
5. [SettingSource](#settingsource)
6. [AgentDefinition](#agentdefinition)
7. [PermissionMode](#permissionmode)
8. [CanUseTool](#canusetool)
9. [ToolPermissionContext](#toolpermissioncontext)
10. [PermissionResult](#permissionresult)
11. [PermissionResultAllow](#permissionresultallow)
12. [PermissionResultDeny](#permissionresultdeny)
13. [PermissionUpdate](#permissionupdate)
14. [SdkBeta](#sdkbeta)
15. [McpServerConfig](#mcpserverconfig)
16. [SdkPluginConfig](#sdkpluginconfig)

---

## SdkMcpTool

使用 `@tool` 装饰器创建的 SDK MCP 工具的定义。

```python
@dataclass
class SdkMcpTool(Generic[T]):
    name: str
    description: str
    input_schema: type[T] | dict[str, Any]
    handler: Callable[[T], Awaitable[dict[str, Any]]]
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `name` | `str` | 工具的唯一标识符 |
| `description` | `str` | 可读描述 |
| `input_schema` | `type[T] \| dict[str, Any]` | 输入验证模式 |
| `handler` | `Callable[[T], Awaitable[dict[str, Any]]]` | 处理工具执行的异步函数 |

---

## ClaudeAgentOptions

Claude Code 查询的配置数据类。

```python
@dataclass
class ClaudeAgentOptions:
    tools: list[str] | ToolsPreset | None = None
    allowed_tools: list[str] = field(default_factory=list)
    system_prompt: str | SystemPromptPreset | None = None
    mcp_servers: dict[str, McpServerConfig] | str | Path = field(default_factory=dict)
    permission_mode: PermissionMode | None = None
    continue_conversation: bool = False
    resume: str | None = None
    max_turns: int | None = None
    max_budget_usd: float | None = None
    disallowed_tools: list[str] = field(default_factory=list)
    model: str | None = None
    fallback_model: str | None = None
    betas: list[SdkBeta] = field(default_factory=list)
    output_format: OutputFormat | None = None
    permission_prompt_tool_name: str | None = None
    cwd: str | Path | None = None
    cli_path: str | Path | None = None
    settings: str | None = None
    add_dirs: list[str | Path] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    extra_args: dict[str, str | None] = field(default_factory=dict)
    max_buffer_size: int | None = None
    debug_stderr: Any = sys.stderr  # Deprecated
    stderr: Callable[[str], None] | None = None
    can_use_tool: CanUseTool | None = None
    hooks: dict[HookEvent, list[HookMatcher]] | None = None
    user: str | None = None
    include_partial_messages: bool = False
    fork_session: bool = False
    agents: dict[str, AgentDefinition] | None = None
    setting_sources: list[SettingSource] | None = None
    max_thinking_tokens: int | None = None
```

### 属性说明

| 属性 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `tools` | `list[str] \| ToolsPreset \| None` | `None` | 工具配置。使用 `{"type": "preset", "preset": "claude_code"}` 获取 Claude Code 的默认工具 |
| `allowed_tools` | `list[str]` | `[]` | 允许的工具名称列表 |
| `system_prompt` | `str \| SystemPromptPreset \| None` | `None` | 系统提示配置。传递字符串自定义，或使用 `{"type": "preset", "preset": "claude_code"}` 获取预设 |
| `mcp_servers` | `dict[str, McpServerConfig] \| str \| Path` | `{}` | MCP 服务器配置或配置文件路径 |
| `permission_mode` | `PermissionMode \| None` | `None` | 工具使用权限模式 |
| `continue_conversation` | `bool` | `False` | 继续最近的对话 |
| `resume` | `str \| None` | `None` | 要恢复的会话 ID |
| `max_turns` | `int \| None` | `None` | 最大对话轮数 |
| `max_budget_usd` | `float \| None` | `None` | 会话的最大预算（美元） |
| `disallowed_tools` | `list[str]` | `[]` | 不允许的工具名称列表 |
| `enable_file_checkpointing` | `bool` | `False` | 启用文件更改跟踪以进行回滚 |
| `model` | `str \| None` | `None` | 要使用的 Claude 模型 |
| `fallback_model` | `str \| None` | `None` | 主模型失败时使用的回退模型 |
| `betas` | `list[SdkBeta]` | `[]` | 要启用的 Beta 功能 |
| `output_format` | `OutputFormat \| None` | `None` | 定义代理结果的输出格式 |
| `permission_prompt_tool_name` | `str \| None` | `None` | 权限提示的 MCP 工具名称 |
| `cwd` | `str \| Path \| None` | `None` | 当前工作目录 |
| `cli_path` | `str \| Path \| None` | `None` | Claude Code CLI 可执行文件的自定义路径 |
| `settings` | `str \| None` | `None` | 设置文件路径 |
| `add_dirs` | `list[str \| Path]` | `[]` | Claude 可以访问的其他目录 |
| `env` | `dict[str, str]` | `{}` | 环境变量 |
| `extra_args` | `dict[str, str \| None]` | `{}` | 直接传递给 CLI 的额外 CLI 参数 |
| `max_buffer_size` | `int \| None` | `None` | 缓冲 CLI stdout 时的最大字节数 |
| `stderr` | `Callable[[str], None] \| None` | `None` | 来自 CLI 的 stderr 输出的回调函数 |
| `can_use_tool` | `CanUseTool \| None` | `None` | 工具权限回调函数 |
| `hooks` | `dict[HookEvent, list[HookMatcher]] \| None` | `None` | 用于拦截事件的钩子配置 |
| `user` | `str \| None` | `None` | 用户标识符 |
| `include_partial_messages` | `bool` | `False` | 包含部分消息流事件 |
| `fork_session` | `bool` | `False` | 恢复时派生到新会话 ID |
| `agents` | `dict[str, AgentDefinition] \| None` | `None` | 以编程方式定义的子代理 |
| `plugins` | `list[SdkPluginConfig]` | `[]` | 从本地路径加载自定义插件 |
| `sandbox` | `SandboxSettings \| None` | `None` | 以编程方式配置沙盒行为 |
| `setting_sources` | `list[SettingSource] \| None` | `None` | 控制从哪些文件系统配置源加载设置 |
| `max_thinking_tokens` | `int \| None` | `None` | 思考块的最大令牌数 |

---

## OutputFormat

结构化输出验证配置。

```python
class OutputFormat(TypedDict):
    type: Literal["json_schema"]
    schema: dict[str, Any]
```

| 字段 | 必需 | 描述 |
|------|------|------|
| `type` | 是 | 必须是 `"json_schema"` 用于 JSON Schema 验证 |
| `schema` | 是 | 输出验证的 JSON Schema 定义 |

---

## SystemPromptPreset

使用可选附加内容配置 Claude Code 的预设系统提示。

```python
class SystemPromptPreset(TypedDict):
    type: Literal["preset"]
    preset: Literal["claude_code"]
    append: NotRequired[str]
```

| 字段 | 必需 | 描述 |
|------|------|------|
| `type` | 是 | 必须是 `"preset"` 以使用预设系统提示 |
| `preset` | 是 | 必须是 `"claude_code"` 以使用 Claude Code 的系统提示 |
| `append` | 否 | 要附加到预设系统提示的其他指令 |

---

## SettingSource

控制 SDK 从哪些基于文件系统的配置源加载设置。

```python
SettingSource = Literal["user", "project", "local"]
```

| 值 | 描述 | 位置 |
|------|------|------|
| `"user"` | 全局用户设置 | `~/.claude/settings.json` |
| `"project"` | 共享项目设置（版本控制） | `.claude/settings.json` |
| `"local"` | 本地项目设置（gitignored） | `.claude/settings.local.json` |

### 默认行为

当 `setting_sources` **省略**或为**`None`**时，SDK **不加载**任何文件系统设置。这为 SDK 应用程序提供了隔离。

### 使用场景

**加载所有文件系统设置（旧行为）：**

```python
options=ClaudeAgentOptions(
    setting_sources=["user", "project", "local"]
)
```

**仅加载特定设置源：**

```python
options=ClaudeAgentOptions(
    setting_sources=["project"]  # 仅 .claude/settings.json
)
```

**测试和 CI 环境：**

```python
options=ClaudeAgentOptions(
    setting_sources=["project"],
    permission_mode="bypassPermissions"
)
```

**加载 CLAUDE.md 项目指令：**

```python
options=ClaudeAgentOptions(
    system_prompt={
        "type": "preset",
        "preset": "claude_code"
    },
    setting_sources=["project"],  # 必需以从项目加载 CLAUDE.md
    allowed_tools=["Read", "Write", "Edit"]
)
```

### 设置优先级

加载多个源时，设置按以下优先级合并（从高到低）：

1. 本地设置（`.claude/settings.local.json`）
2. 项目设置（`.claude/settings.json`）
3. 用户设置（`~/.claude/settings.json`）

编程选项（如 `agents`、`allowed_tools`）始终覆盖文件系统设置。

---

## AgentDefinition

以编程方式定义的子代理的配置。

```python
@dataclass
class AgentDefinition:
    description: str
    prompt: str
    tools: list[str] | None = None
    model: Literal["sonnet", "opus", "haiku", "inherit"] | None = None
```

| 字段 | 必需 | 描述 |
|------|------|------|
| `description` | 是 | 何时使用此代理的自然语言描述 |
| `tools` | 否 | 允许的工具名称数组。如果省略，继承所有工具 |
| `prompt` | 是 | 代理的系统提示 |
| `model` | 否 | 此代理的模型覆盖。如果省略，使用主模型 |

---

## PermissionMode

控制工具执行的权限模式。

```python
PermissionMode = Literal[
    "default",           # 标准权限行为
    "acceptEdits",       # 自动接受文件编辑
    "plan",              # 计划模式 - 无执行
    "bypassPermissions"  # 绕过所有权限检查（谨慎使用）
]
```

| 模式 | 描述 |
|------|------|
| `default` | 标准权限行为，工具使用需要用户确认 |
| `acceptEdits` | 自动接受文件编辑操作 |
| `plan` | 计划模式，不允许执行 |
| `bypassPermissions` | 绕过所有权限检查（谨慎使用） |

---

## CanUseTool

工具权限回调函数的类型别名。

```python
CanUseTool = Callable[
    [str, dict[str, Any], ToolPermissionContext],
    Awaitable[PermissionResult]
]
```

回调接收：
- `tool_name`: 被调用工具的名称
- `input_data`: 工具的输入参数
- `context`: 带有附加信息的 `ToolPermissionContext`

返回 `PermissionResult`（`PermissionResultAllow` 或 `PermissionResultDeny`）。

---

## ToolPermissionContext

传递给工具权限回调的上下文信息。

```python
@dataclass
class ToolPermissionContext:
    signal: Any | None = None  # 未来：中止信号支持
    suggestions: list[PermissionUpdate] = field(default_factory=list)
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `signal` | `Any \| None` | 为未来中止信号支持保留 |
| `suggestions` | `list[PermissionUpdate]` | 来自 CLI 的权限更新建议 |

---

## PermissionResult

权限回调结果的联合类型。

```python
PermissionResult = PermissionResultAllow | PermissionResultDeny
```

---

## PermissionResultAllow

指示应允许工具调用的结果。

```python
@dataclass
class PermissionResultAllow:
    behavior: Literal["allow"] = "allow"
    updated_input: dict[str, Any] | None = None
    updated_permissions: list[PermissionUpdate] | None = None
```

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `behavior` | `Literal["allow"]` | `"allow"` | 必须是 "allow" |
| `updated_input` | `dict[str, Any] \| None` | `None` | 使用修改后的输入代替原始输入 |
| `updated_permissions` | `list[PermissionUpdate] \| None` | `None` | 要应用的权限更新 |

---

## PermissionResultDeny

指示应拒绝工具调用的结果。

```python
@dataclass
class PermissionResultDeny:
    behavior: Literal["deny"] = "deny"
    message: str = ""
    interrupt: bool = False
```

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `behavior` | `Literal["deny"]` | `"deny"` | 必须是 "deny" |
| `message` | `str` | `""` | 解释为何拒绝工具的消息 |
| `interrupt` | `bool` | `False` | 是否中断当前执行 |

---

## PermissionUpdate

以编程方式更新权限的配置。

```python
@dataclass
class PermissionUpdate:
    type: Literal[
        "addRules",
        "replaceRules",
        "removeRules",
        "setMode",
        "addDirectories",
        "removeDirectories",
    ]
    rules: list[PermissionRuleValue] | None = None
    behavior: Literal["allow", "deny", "ask"] | None = None
    mode: PermissionMode | None = None
    directories: list[str] | None = None
    destination: Literal["userSettings", "projectSettings", "localSettings", "session"] | None = None
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `type` | `Literal[...]` | 权限更新操作的类型 |
| `rules` | `list[PermissionRuleValue] \| None` | add/replace/remove 操作的规则 |
| `behavior` | `Literal["allow", "deny", "ask"] \| None` | 基于规则操作的行为 |
| `mode` | `PermissionMode \| None` | setMode 操作的模式 |
| `directories` | `list[str] \| None` | add/remove 目录操作的目录 |
| `destination` | `Literal[...] \| None` | 应用权限更新的位置 |

---

## SdkBeta

SDK Beta 功能的 字面量类型。

```python
SdkBeta = Literal["context-1m-2025-08-07"]
```

与 `ClaudeAgentOptions` 中的 `betas` 字段一起使用以启用 Beta 功能。

---

## McpServerConfig

MCP 服务器配置的联合类型。

```python
McpServerConfig = McpStdioServerConfig | McpSSEServerConfig | McpHttpServerConfig | McpSdkServerConfig
```

### McpStdioServerConfig

```python
class McpStdioServerConfig(TypedDict):
    type: NotRequired[Literal["stdio"]]  # 向后兼容可选
    command: str
    args: NotRequired[list[str]]
    env: NotRequired[dict[str, str]]
```

### McpSSEServerConfig

```python
class McpSSEServerConfig(TypedDict):
    type: Literal["sse"]
    url: str
    headers: NotRequired[dict[str, str]]
```

### McpHttpServerConfig

```python
class McpHttpServerConfig(TypedDict):
    type: Literal["http"]
    url: str
    headers: NotRequired[dict[str, str]]
```

### McpSdkServerConfig

```python
class McpSdkServerConfig(TypedDict):
    type: Literal["sdk"]
    name: str
    instance: Any  # MCP 服务器实例
```

---

## SdkPluginConfig

在 SDK 中加载插件的配置。

```python
class SdkPluginConfig(TypedDict):
    type: Literal["local"]
    path: str
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `type` | `Literal["local"]` | 必须是 `"local"`（目前仅支持本地插件） |
| `path` | `str` | 插件目录的绝对或相对路径 |

**示例：**

```python
plugins=[
    {"type": "local", "path": "./my-plugin"},
    {"type": "local", "path": "/absolute/path/to/plugin"}
]
```
