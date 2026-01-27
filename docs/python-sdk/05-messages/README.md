# 05. 消息与内容块类型

## 目录

1. [消息类型 (Message Types)](#消息类型-message-types)
2. [内容块类型 (Content Block Types)](#内容块类型-content-block-types)

---

## 消息类型 (Message Types)

### Message

所有可能消息的联合类型。

```python
Message = UserMessage | AssistantMessage | SystemMessage | ResultMessage | StreamEvent
```

---

### UserMessage

用户输入消息。

```python
@dataclass
class UserMessage:
    content: str | list[ContentBlock]
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `content` | `str \| list[ContentBlock]` | 用户输入内容 |

---

### AssistantMessage

带有内容块的助手响应消息。

```python
@dataclass
class AssistantMessage:
    content: list[ContentBlock]
    model: str
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `content` | `list[ContentBlock]` | 响应内容块列表 |
| `model` | `str` | 使用的模型名称 |

---

### SystemMessage

带有元数据的系统消息。

```python
@dataclass
class SystemMessage:
    subtype: str
    data: dict[str, Any]
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `subtype` | `str` | 消息子类型 |
| `data` | `dict[str, Any]` | 元数据字典 |

---

### ResultMessage

带有成本和使用信息的最终结果消息。

```python
@dataclass
class ResultMessage:
    subtype: str
    duration_ms: int
    duration_api_ms: int
    is_error: bool
    num_turns: int
    session_id: str
    total_cost_usd: float | None = None
    usage: dict[str, Any] | None = None
    result: str | None = None
    structured_output: Any = None
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `subtype` | `str` | 结果子类型 |
| `duration_ms` | `int` | 总持续时间（毫秒） |
| `duration_api_ms` | `int` | API 调用持续时间（毫秒） |
| `is_error` | `bool` | 是否为错误结果 |
| `num_turns` | `int` | 对话轮数 |
| `session_id` | `str` | 会话标识符 |
| `total_cost_usd` | `float \| None` | 总成本（美元） |
| `usage` | `dict[str, Any] \| None` | 使用统计信息 |
| `result` | `str \| None` | 结果文本 |
| `structured_output` | `Any` | 结构化输出数据 |

---

### StreamEvent

流式传输期间部分消息更新的流事件。仅在 `ClaudeAgentOptions` 中设置 `include_partial_messages=True` 时接收。

```python
@dataclass
class StreamEvent:
    uuid: str
    session_id: str
    event: dict[str, Any]  # 原始 Anthropic API 流事件
    parent_tool_use_id: str | None = None
```

| 字段 | 类型 | 描述 |
|------|------|------|
| `uuid` | `str` | 此事件的唯一标识符 |
| `session_id` | `str` | 会话标识符 |
| `event` | `dict[str, Any]` | 原始 Anthropic API 流事件数据 |
| `parent_tool_use_id` | `str \| None` | 父工具使用 ID（如果此事件来自子代理） |

---

## 内容块类型 (Content Block Types)

### ContentBlock

所有内容块的联合类型。

```python
ContentBlock = TextBlock | ThinkingBlock | ToolUseBlock | ToolResultBlock
```

---

### TextBlock

文本内容块。

```python
@dataclass
class TextBlock:
    text: str
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `text` | `str` | 文本内容 |

---

### ThinkingBlock

思考内容块（用于具有思考能力的模型）。

```python
@dataclass
class ThinkingBlock:
    thinking: str
    signature: str
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `thinking` | `str` | 思考内容 |
| `signature` | `str` | 签名 |

---

### ToolUseBlock

工具使用请求块。

```python
@dataclass
class ToolUseBlock:
    id: str
    name: str
    input: dict[str, Any]
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `id` | `str` | 工具使用 ID |
| `name` | `str` | 工具名称 |
| `input` | `dict[str, Any]` | 工具输入参数 |

---

### ToolResultBlock

工具执行结果块。

```python
@dataclass
class ToolResultBlock:
    tool_use_id: str
    content: str | list[dict[str, Any]] | None = None
    is_error: bool | None = None
```

| 属性 | 类型 | 描述 |
|------|------|------|
| `tool_use_id` | `str` | 工具使用 ID |
| `content` | `str \| list[dict[str, Any]] \| None` | 结果内容 |
| `is_error` | `bool \| None` | 是否为错误 |

---

## 消息处理示例

### 过滤特定消息类型

```python
from claude_agent_sdk import query, AssistantMessage, TextBlock, ResultMessage

async def process_messages():
    async for message in query(prompt="你好"):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"文本: {block.text}")
        elif isinstance(message, ResultMessage):
            print(f"完成! 成本: ${message.total_cost_usd}")
```

### 监控工具使用

```python
from claude_agent_sdk import ClaudeSDKClient, ToolUseBlock, ToolResultBlock

async def monitor_tools():
    async with ClaudeSDKClient() as client:
        await client.query("创建一个文件")

        async for message in client.receive_messages():
            if hasattr(message, 'content'):
                for block in message.content:
                    if isinstance(block, ToolUseBlock):
                        print(f"使用工具: {block.name}")
                    elif isinstance(block, ToolResultBlock):
                        if block.is_error:
                            print("工具执行出错!")
```

### 流式事件处理

```python
from claude_agent_sdk import query, ClaudeAgentOptions, StreamEvent

async def handle_stream_events():
    options = ClaudeAgentOptions(
        include_partial_messages=True
    )

    async for message in query(
        prompt="写一首诗",
        options=options
    ):
        if isinstance(message, StreamEvent):
            print(f"流事件: {message.event}")
```
