# 10. 错误类型

Python SDK 中所有异常类的完整参考。

---

## 目录

1. [ClaudeSDKError](#claudesdkerror)
2. [CLINotFoundError](#clinotfounderror)
3. [CLIConnectionError](#cliconnectionerror)
4. [ProcessError](#processerror)
5. [CLIJSONDecodeError](#clijsondecodeerror)

---

## ClaudeSDKError

所有 SDK 错误的基础异常类。

```python
class ClaudeSDKError(Exception):
    """Claude SDK 的基础错误"""
```

### 使用示例

```python
from claude_agent_sdk import ClaudeSDKError

try:
    # SDK 操作
    pass
except ClaudeSDKError as e:
    print(f"SDK 错误: {e}")
```

---

## CLINotFoundError

当未安装或找不到 Claude Code CLI 时引发。

```python
class CLINotFoundError(CLIConnectionError):
    def __init__(self, message: str = "Claude Code 未找到", cli_path: str | None = None):
        """
        参数:
            message: 错误消息（默认: "Claude Code 未找到"）
            cli_path: 未找到的 CLI 的可选路径
        """
```

### 使用示例

```python
from claude_agent_sdk import query, CLINotFoundError

try:
    async for message in query(prompt="你好"):
        print(message)
except CLINotFoundError as e:
    print(f"Claude Code CLI 未安装!")
    print(f"请运行: npm install -g @anthropic-ai/claude-code")
    if e.cli_path:
        print(f"查找路径: {e.cli_path}")
```

---

## CLIConnectionError

当连接到 Claude Code 失败时引发。

```python
class CLIConnectionError(ClaudeSDKError):
    """连接到 Claude Code 失败"""
```

### 使用示例

```python
from claude_agent_sdk import query, CLIConnectionError

try:
    async for message in query(prompt="你好"):
        print(message)
except CLIConnectionError as e:
    print(f"无法连接到 Claude Code: {e}")
    print("请确保 Claude Code CLI 正在运行")
```

---

## ProcessError

当 Claude Code 进程失败时引发。

```python
class ProcessError(ClaudeSDKError):
    def __init__(self, message: str, exit_code: int | None = None, stderr: str | None = None):
        self.exit_code = exit_code
        self.stderr = stderr
```

### 属性

| 属性 | 类型 | 描述 |
|------|------|------|
| `exit_code` | `int \| None` | 进程退出代码 |
| `stderr` | `str \| None` | 标准错误输出 |

### 使用示例

```python
from claude_agent_sdk import query, ProcessError

try:
    async for message in query(prompt="你好"):
        print(message)
except ProcessError as e:
    print(f"进程失败!")
    print(f"退出代码: {e.exit_code}")
    if e.stderr:
        print(f"错误输出: {e.stderr}")
```

---

## CLIJSONDecodeError

当 JSON 解析失败时引发。

```python
class CLIJSONDecodeError(ClaudeSDKError):
    def __init__(self, line: str, original_error: Exception):
        """
        参数:
            line: 解析失败的行
            original_error: 原始 JSON 解码异常
        """
        self.line = line
        self.original_error = original_error
```

### 属性

| 属性 | 类型 | 描述 |
|------|------|------|
| `line` | `str` | 解析失败的行 |
| `original_error` | `Exception` | 原始 JSON 解码异常 |

### 使用示例

```python
from claude_agent_sdk import query, CLIJSONDecodeError

try:
    async for message in query(prompt="你好"):
        print(message)
except CLIJSONDecodeError as e:
    print(f"JSON 解析失败!")
    print(f"问题行: {e.line}")
    print(f"原始错误: {e.original_error}")
```

---

## 完整错误处理示例

```python
from claude_agent_sdk import (
    query,
    ClaudeSDKError,
    CLINotFoundError,
    CLIConnectionError,
    ProcessError,
    CLIJSONDecodeError
)
import asyncio

async def safe_query(prompt: str):
    """带有完整错误处理的安全查询"""
    try:
        async for message in query(prompt=prompt):
            print(message)
    except CLINotFoundError as e:
        print("❌ Claude Code CLI 未安装")
        print("请运行: npm install -g @anthropic-ai/claude-code")
    except CLIConnectionError as e:
        print("❌ 无法连接到 Claude Code")
        print("请确保 CLI 正在运行")
    except ProcessError as e:
        print(f"❌ 进程失败 (退出代码: {e.exit_code})")
        if e.stderr:
            print(f"错误: {e.stderr}")
    except CLIJSONDecodeError as e:
        print("❌ 响应解析失败")
        print(f"问题行: {e.line[:100]}...")
    except ClaudeSDKError as e:
        print(f"❌ SDK 错误: {e}")

asyncio.run(safe_query("你好"))
```

---

## 错误处理最佳实践

### 1. 分层错误处理

```python
async def layered_error_handling():
    try:
        async for message in query(prompt="创建文件"):
            print(message)
    except (CLINotFoundError, CLIConnectionError) as e:
        # CLI 未安装或无法连接 - 致命错误
        print(f"致命错误: {e}")
        raise
    except ProcessError as e:
        # 进程失败 - 可能是临时问题
        if e.exit_code == 1:
            print("命令失败，尝试重试...")
        else:
            print(f"进程错误: {e}")
    except Exception as e:
        # 未预期的错误
        print(f"未预期的错误: {e}")
```

### 2. 带重试的错误处理

```python
import asyncio

async def query_with_retry(prompt: str, max_retries: int = 3):
    """带有重试逻辑的查询"""
    for attempt in range(max_retries):
        try:
            async for message in query(prompt=prompt):
                print(message)
            return  # 成功
        except ProcessError as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 指数退避
                print(f"尝试 {attempt + 1} 失败，{wait_time}秒后重试...")
                await asyncio.sleep(wait_time)
            else:
                raise
        except ClaudeSDKError:
            raise  # 其他错误不重试
```

### 3. 详细错误日志记录

```python
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def query_with_logging(prompt: str):
    """带有详细错误日志记录的查询"""
    try:
        async for message in query(prompt=prompt):
            print(message)
    except ClaudeSDKError as e:
        logger.error(
            f"SDK 错误: {type(e).__name__}",
            extra={
                "error_type": type(e).__name__,
                "error_message": str(e),
                "prompt": prompt[:100]  # 记录提示的前 100 个字符
            }
        )
        if hasattr(e, 'exit_code'):
            logger.error(f"退出代码: {e.exit_code}")
        if hasattr(e, 'stderr'):
            logger.error(f"标准错误: {e.stderr}")
        raise
```

---

## 错误类型继承层次

```
Exception
    │
    └── ClaudeSDKError (基础 SDK 错误)
            │
            ├── CLIConnectionError (连接失败)
            │       │
            │       └── CLINotFoundError (CLI 未找到)
            │
            ├── ProcessError (进程失败)
            │       ├── exit_code: int
            │       └── stderr: str
            │
            └── CLIJSONDecodeError (JSON 解析失败)
                    ├── line: str
                    └── original_error: Exception
```

此层次结构允许在不同粒度级别捕获错误：
- 捕获 `ClaudeSDKError` 处理所有 SDK 错误
- 捕获 `CLIConnectionError` 处理连接相关问题
- 捕获特定的错误类进行精确处理
