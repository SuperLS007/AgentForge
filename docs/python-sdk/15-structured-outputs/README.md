# 15. 结构化输出 (Structured Outputs)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/structured-outputs
>
> 从代理工作流获取经过验证的 JSON 结果

## 目录

1. [概述](#概述)
2. [为什么使用结构化输出](#为什么使用结构化输出)
3. [结构化输出如何工作](#结构化输出如何工作)
4. [支持的 JSON Schema 功能](#支持的-json-schema-功能)
5. [实现示例](#实现示例)
6. [错误处理](#错误处理)

---

## 概述

从代理工作流获取结构化的、经过验证的 JSON。Agent SDK 通过 JSON Schemas 支持结构化输出，确保您的代理以您需要的确切格式返回数据。

### 何时使用结构化输出

当您需要在代理完成包含工具的多轮工作流（文件搜索、命令执行、网络研究等）后获得经过验证的 JSON 时，请使用结构化输出。

**对于不使用工具的单个 API 调用，请参阅 API 结构化输出。**

---

## 为什么使用结构化输出

结构化输出为您的应用程序提供可靠的、类型安全的集成：

| 功能 | 描述 |
|------|------|
| **经过验证的结构** | 始终接收与您的架构匹配的有效 JSON |
| **简化集成** | 无需解析或验证代码 |
| **类型安全** | 与 TypeScript 或 Python 类型提示一起使用以实现端到端安全 |
| **清晰分离** | 将输出要求与任务说明分开定义 |
| **工具自主性** | 代理选择使用哪些工具，同时保证输出格式 |

---

## 结构化输出如何工作

### 步骤流程

```
┌─────────────────────────────────────────────────────────────┐
│                   结构化输出工作流程                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. 定义 JSON 架构                                            │
│      │                                                      │
│      ▼                                                      │
│  ┌──────────────┐                                          │
│  │ 创建 Schema  │ ← 描述您想要的 JSON 结构                   │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  2. 添加 outputFormat 参数                                     │
│      │                                                      │
│      ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 配置查询选项  │ ← outputFormat: {type: "json_schema"}    │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  3. 运行查询                                                │
│      │                                                      │
│      ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 代理执行任务  │ ← 使用工具（文件、命令、搜索等）             │
│  └──────┬───────┘                                          │
│         │                                                   │
│         ▼                                                   │
│  4. 访问输出                                                │
│      │                                                      │
│      ▼                                                   │
│  ┌──────────────┐                                          │
│  │ 获取验证结果  │ ← message.structured_output               │
│  └──────────────┘                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 支持的 JSON Schema 功能

Agent SDK 支持与 API 结构化输出相同的 JSON Schema 功能和限制。

### 主要支持的功能

| 类别 | 功能 |
|------|------|
| **基本类型** | object, array, string, integer, number, boolean, null |
| **验证关键字** | enum, const, required, additionalProperties（必须为 false） |
| **字符串格式** | date-time, date, email, uri, uuid 等 |
| **引用** | $ref, $def 和 definitions |

### 支持的完整功能列表

- 所有基本类型：object、array、string、integer、number、boolean、null
- `enum`、`const`、`required`、`additionalProperties`（必须为 `false`）
- 字符串格式：`date-time`、`date`、`email`、`uri`、`uuid` 等
- `$ref`、`$def` 和 `definitions`

> 有关支持的功能、限制和正则表达式模式支持的完整详细信息，请参阅 API 文档中的 JSON Schema 限制。

---

## 实现示例

### 基本结构化输出

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 定义架构
schema = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "tags": {
            "type": "array",
            "items": {"type": "string"}
        },
        "priority": {
            "type": "number",
            "minimum": 1,
            "maximum": 5
        }
    },
    "required": ["title", "summary", "priority"]
}

# 使用结构化输出
async for message in query(
    prompt="分析此文档并提取关键信息",
    options=ClaudeAgentOptions(
        output_format={"type": "json_schema", "schema": schema}
    )
):
    if message.type == "result" and hasattr(message, 'structured_output'):
        data = message.structured_output
        print(f"标题: {data['title']}")
        print(f"标签: {data['tags']}")
        print(f"优先级: {data['priority']}")
```

### TODO 跟踪代理示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 定义 TODO 提取的结构
todo_schema = {
    "type": "object",
    "properties": {
        "todos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "file": {"type": "string"},
                    "line": {"type": "number"},
                    "author": {"type": "string"},
                    "date": {"type": "string"}
                },
                "required": ["text", "file", "line"]
            }
        },
        "total_count": {"type": "number"}
    },
    "required": ["todos", "total_count"]
}

# 代理使用 Grep 查找 TODO，使用 Bash 获取 git blame 信息
async for message in query(
    prompt="在 src/ 中查找所有 TODO 注释并识别谁添加了它们",
    options=ClaudeAgentOptions(
        output_format={
            "type": "json_schema",
            "schema": todo_schema
        }
    )
):
    if message.type == "result" and hasattr(message, 'structured_output'):
        data = message.structured_output
        print(f"找到 {data['total_count']} 个 TODO")

        for todo in data['todos']:
            print(f"{todo['file']}:{todo['line']} - {todo['text']}")
            if todo.get('author'):
                print(f"  由 {todo['author']} 在 {todo['date']} 添加")
```

### 复杂嵌套架构

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 复杂嵌套架构
complex_schema = {
    "type": "object",
    "properties": {
        "analysis": {
            "type": "object",
            "properties": {
                "sentiment": {
                    "type": "string",
                    "enum": ["positive", "neutral", "negative"]
                },
                "confidence": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1
                },
                "keywords": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "word": {"type": "string"},
                            "score": {"type": "number"}
                        },
                        "required": ["word", "score"]
                    }
                }
            },
            "required": ["sentiment", "confidence"]
        }
    },
    "required": ["analysis"]
}

async for message in query(
    prompt="分析这段文本的情感",
    options=ClaudeAgentOptions(
        output_format={"type": "json_schema", "schema": complex_schema}
    )
):
    if message.type == "result" and hasattr(message, 'structured_output'):
        # 结果保证符合架构
        print(message.structured_output)
```

### 使用 Pydantic 定义架构

```python
from claude_agent_sdk import query, ClaudeAgentOptions
from pydantic import BaseModel
from typing import List

class TodoItem(BaseModel):
    text: str
    file: str
    line: int
    author: str | None = None
    date: str | None = None

class TodoReport(BaseModel):
    todos: List[TodoItem]
    total_count: int

# 将 Pydantic 模型转换为 JSON Schema
schema = TodoReport.model_json_schema()

async for message in query(
    prompt="查找所有 TODO 注释",
    options=ClaudeAgentOptions(
        output_format={"type": "json_schema", "schema": schema}
    )
):
    if message.type == "result" and hasattr(message, 'structured_output'):
        # 可以将结果解析回 Pydantic 模型
        report = TodoReport(**message.structured_output)
        print(f"找到 {report.total_count} 个 TODO")
```

---

## 错误处理

如果代理无法生成与您的架构匹配的有效输出，您将收到一个错误结果：

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="分析数据",
    options=ClaudeAgentOptions(
        output_format={"type": "json_schema", "schema": my_schema}
    )
):
    if message.type == "result":
        if message.subtype == "success" and hasattr(message, 'structured_output'):
            print(message.structured_output)
        elif message.subtype == "error_max_structured_output_retries":
            print("无法产生有效输出")
```

---

## 相关资源

- [JSON Schema 文档](https://json-schema.org/)
- [API 结构化输出](https://docs.anthropic.com/) - 用于单个 API 调用
- [自定义工具](../07-tools/README.md) - 为您的代理定义工具
- [Python SDK 参考](../README.md) - 完整的 Python API

---

**最后更新**: 2026-01-27
