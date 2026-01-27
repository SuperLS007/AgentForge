# 07. 工具输入/输出类型

所有内置 Claude Code 工具的输入/输出模式文档。

> 虽然 Python SDK 不将这些导出为类型，但它们代表消息中工具输入和输出的结构。

---

## 目录

1. [Task](#task)
2. [AskUserQuestion](#askuserquestion)
3. [Bash](#bash)
4. [Edit](#edit)
5. [Read](#read)
6. [Write](#write)
7. [Glob](#glob)
8. [Grep](#grep)
9. [NotebookEdit](#notebookedit)
10. [WebFetch](#webfetch)
11. [WebSearch](#websearch)
12. [TodoWrite](#todowrite)
13. [BashOutput](#bashoutput)
14. [KillBash](#killbash)
15. [ExitPlanMode](#exitplanmode)
16. [ListMcpResources](#listmcpresources)
17. [ReadMcpResource](#readmcpresource)

---

## Task

**工具名称**: `Task`

启动专门的子代理执行任务。

### 输入

```python
{
    "description": str,      # 任务的简短描述（3-5 个词）
    "prompt": str,           # 代理要执行的任务
    "subagent_type": str     # 要使用的专业化代理类型
}
```

### 输出

```python
{
    "result": str,                    # 来自子代理的最终结果
    "usage": dict | None,             # 令牌使用统计
    "total_cost_usd": float | None,  # 总成本（美元）
    "duration_ms": int | None         # 执行持续时间（毫秒）
}
```

---

## AskUserQuestion

**工具名称**: `AskUserQuestion`

在执行期间向用户提出澄清问题。

### 输入

```python
{
    "questions": [                    # 向用户提出的问题（1-4 个）
        {
            "question": str,          # 向用户提出的完整问题
            "header": str,            # 非常短的标签显示为芯片/标记（最多 12 个字符）
            "options": [              # 可用选择（2-4 个选项）
                {
                    "label": str,         # 此选项的显示文本（1-5 个词）
                    "description": str    # 此选项含义的解释
                }
            ],
            "multiSelect": bool       # 设置为 true 允许多选
        }
    ],
    "answers": dict | None            # 由权限系统填充的用户答案
}
```

### 输出

```python
{
    "questions": [                    # 提出的问题
        {
            "question": str,
            "header": str,
            "options": [{"label": str, "description": str}],
            "multiSelect": bool
        }
    ],
    "answers": dict[str, str]         # 将问题文本映射到答案字符串
                                      # 多选答案用逗号分隔
}
```

---

## Bash

**工具名称**: `Bash`

执行 shell 命令。

### 输入

```python
{
    "command": str,                  # 要执行的命令
    "timeout": int | None,           # 可选超时（毫秒，最大 600000）
    "description": str | None,       # 清晰简洁的描述（5-10 个词）
    "run_in_background": bool | None # 设置为 true 在后台运行
}
```

### 输出

```python
{
    "output": str,              # 合并的标准输出和标准错误
    "exitCode": int,            # 命令的退出代码
    "killed": bool | None,      # 命令是否因超时而被终止
    "shellId": str | None       # 后台进程的 shell ID
}
```

---

## Edit

**工具名称**: `Edit`

编辑文件（字符串替换）。

### 输入

```python
{
    "file_path": str,           # 要修改的文件的绝对路径
    "old_string": str,          # 要替换的文本
    "new_string": str,          # 替换后的文本
    "replace_all": bool | None  # 替换所有出现（默认 False）
}
```

### 输出

```python
{
    "message": str,      # 确认消息
    "replacements": int, # 替换次数
    "file_path": str     # 编辑的文件路径
}
```

---

## Read

**工具名称**: `Read`

读取文件内容。

### 输入

```python
{
    "file_path": str,       # 要读取的文件的绝对路径
    "offset": int | None,   # 开始读取的行号
    "limit": int | None     # 要读取的行数
}
```

### 输出（文本文件）

```python
{
    "content": str,         # 带行号的文件内容
    "total_lines": int,     # 文件中的总行数
    "lines_returned": int   # 实际返回的行数
}
```

### 输出（图像）

```python
{
    "image": str,       # Base64 编码的图像数据
    "mime_type": str,   # 图像 MIME 类型
    "file_size": int    # 文件大小（字节）
}
```

---

## Write

**工具名称**: `Write`

写入文件内容。

### 输入

```python
{
    "file_path": str,  # 要写入的文件的绝对路径
    "content": str     # 要写入文件的内容
}
```

### 输出

```python
{
    "message": str,        # 成功消息
    "bytes_written": int,  # 写入的字节数
    "file_path": str       # 写入的文件路径
}
```

---

## Glob

**工具名称**: `Glob`

使用 glob 模式查找文件。

### 输入

```python
{
    "pattern": str,       # 用于匹配文件的 glob 模式
    "path": str | None    # 搜索目录（默认为 cwd）
}
```

### 输出

```python
{
    "matches": list[str],  # 匹配文件路径数组
    "count": int,          # 找到的匹配数
    "search_path": str     # 使用的搜索目录
}
```

---

## Grep

**工具名称**: `Grep`

在文件中搜索模式（正则表达式）。

### 输入

```python
{
    "pattern": str,                    # 正则表达式模式
    "path": str | None,                # 搜索的文件或目录
    "glob": str | None,                # 过滤文件的 glob 模式
    "type": str | None,                # 搜索的文件类型
    "output_mode": str | None,         # "content"、"files_with_matches" 或 "count"
    "-i": bool | None,                 # 不区分大小写搜索
    "-n": bool | None,                 # 显示行号
    "-B": int | None,                  # 每个匹配前显示的行数
    "-A": int | None,                  # 每个匹配后显示的行数
    "-C": int | None,                  # 每个匹配前后显示的行数
    "head_limit": int | None,          # 将输出限制为前 N 行/条目
    "multiline": bool | None           # 启用多行模式
}
```

### 输出（content 模式）

```python
{
    "matches": [
        {
            "file": str,
            "line_number": int | None,
            "line": str,
            "before_context": list[str] | None,
            "after_context": list[str] | None
        }
    ],
    "total_matches": int
}
```

### 输出（files_with_matches 模式）

```python
{
    "files": list[str],  # 包含匹配的文件
    "count": int         # 有匹配的文件数
}
```

---

## NotebookEdit

**工具名称**: `NotebookEdit`

编辑 Jupyter notebook 单元格。

### 输入

```python
{
    "notebook_path": str,                     # Jupyter notebook 的绝对路径
    "cell_id": str | None,                    # 要编辑的单元格 ID
    "new_source": str,                        # 单元格的新源代码
    "cell_type": "code" | "markdown" | None,  # 单元格类型
    "edit_mode": "replace" | "insert" | "delete" | None  # 编辑操作类型
}
```

### 输出

```python
{
    "message": str,                              # 成功消息
    "edit_type": "replaced" | "inserted" | "deleted",  # 执行的编辑类型
    "cell_id": str | None,                       # 受影响的单元格 ID
    "total_cells": int                           # 编辑后 notebook 中的总单元格数
}
```

---

## WebFetch

**工具名称**: `WebFetch`

获取网页内容并用 AI 处理。

### 输入

```python
{
    "url": str,     # 获取内容的 URL
    "prompt": str   # 对获取的内容运行的提示
}
```

### 输出

```python
{
    "response": str,           # AI 模型对提示的响应
    "url": str,                # 获取的 URL
    "final_url": str | None,   # 重定向后的最终 URL
    "status_code": int | None  # HTTP 状态码
}
```

---

## WebSearch

**工具名称**: `WebSearch`

搜索网络。

### 输入

```python
{
    "query": str,                        # 要使用的搜索查询
    "allowed_domains": list[str] | None, # 仅包含来自这些域的结果
    "blocked_domains": list[str] | None  # 从不包含来自这些域的结果
}
```

### 输出

```python
{
    "results": [
        {
            "title": str,
            "url": str,
            "snippet": str,
            "metadata": dict | None
        }
    ],
    "total_results": int,
    "query": str
}
```

---

## TodoWrite

**工具名称**: `TodoWrite`

管理待办事项列表。

### 输入

```python
{
    "todos": [
        {
            "content": str,                              # 任务描述
            "status": "pending" | "in_progress" | "completed",  # 任务状态
            "activeForm": str                            # 描述的主动形式
        }
    ]
}
```

### 输出

```python
{
    "message": str,  # 成功消息
    "stats": {
        "total": int,
        "pending": int,
        "in_progress": int,
        "completed": int
    }
}
```

---

## BashOutput

**工具名称**: `BashOutput`

获取后台 shell 的输出。

### 输入

```python
{
    "bash_id": str,       # 后台 shell 的 ID
    "filter": str | None  # 可选的过滤输出行的正则表达式
}
```

### 输出

```python
{
    "output": str,                                      # 自上次检查以来的新输出
    "status": "running" | "completed" | "failed",       # 当前 shell 状态
    "exitCode": int | None                              # 完成时的退出代码
}
```

---

## KillBash

**工具名称**: `KillBash`

终止后台 shell。

### 输入

```python
{
    "shell_id": str  # 要终止的后台 shell 的 ID
}
```

### 输出

```python
{
    "message": str,  # 成功消息
    "shell_id": str  # 被终止的 shell 的 ID
}
```

---

## ExitPlanMode

**工具名称**: `ExitPlanMode`

退出计划模式并执行计划。

### 输入

```python
{
    "plan": str  # 要由用户批准的计划
}
```

### 输出

```python
{
    "message": str,          # 确认消息
    "approved": bool | None  # 用户是否批准了计划
}
```

---

## ListMcpResources

**工具名称**: `ListMcpResources`

列出 MCP 服务器的可用资源。

### 输入

```python
{
    "server": str | None  # 可选的服务器名称以过滤资源
}
```

### 输出

```python
{
    "resources": [
        {
            "uri": str,
            "name": str,
            "description": str | None,
            "mimeType": str | None,
            "server": str
        }
    ],
    "total": int
}
```

---

## ReadMcpResource

**工具名称**: `ReadMcpResource`

读取 MCP 资源。

### 输入

```python
{
    "server": str,  # MCP 服务器名称
    "uri": str      # 要读取的资源 URI
}
```

### 输出

```python
{
    "contents": [
        {
            "uri": str,
            "mimeType": str | None,
            "text": str | None,
            "blob": str | None
        }
    ],
    "server": str
}
```

---

## 工具使用示例

### 组合使用多个工具

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async def multi_tool_example():
    options = ClaudeAgentOptions(
        allowed_tools=["Glob", "Read", "Grep"],
        permission_mode="acceptEdits"
    )

    async for message in query(
        prompt="在项目中找到所有 Python 文件并搜索 'import asyncio'",
        options=options
    ):
        print(message)
```

### 后台命令管理

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

async def background_task():
    options = ClaudeAgentOptions(
        allowed_tools=["Bash", "BashOutput", "KillBash"],
        permission_mode="acceptEdits"
    )

    async with ClaudeSDKClient(options=options) as client:
        # 启动后台任务
        await client.query("在后台运行测试套件")

        # 检查输出
        await client.query("检查后台任务的输出状态")
```
