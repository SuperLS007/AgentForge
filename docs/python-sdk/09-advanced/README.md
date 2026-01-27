# 09. 高级特性与示例

## 目录

1. [构建持续对话界面](#构建持续对话界面)
2. [使用钩子修改行为](#使用钩子修改行为)
3. [实时进度监控](#实时进度监控)
4. [基本文件操作](#基本文件操作)
5. [错误处理](#错误处理)
6. [流模式与客户端](#流模式与客户端)
7. [使用自定义工具](#使用自定义工具)

---

## 构建持续对话界面

```python
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage, TextBlock
import asyncio

class ConversationSession:
    """维护与 Claude 的单一对话会话"""

    def __init__(self, options: ClaudeAgentOptions = None):
        self.client = ClaudeSDKClient(options)
        self.turn_count = 0

    async def start(self):
        await self.client.connect()
        print("启动对话会话。Claude 将记住上下文。")
        print("命令: 'exit' 退出, 'interrupt' 停止当前任务, 'new' 新会话")

        while True:
            user_input = input(f"\n[轮次 {self.turn_count + 1}] 你: ")

            if user_input.lower() == 'exit':
                break
            elif user_input.lower() == 'interrupt':
                await self.client.interrupt()
                print("任务已中断！")
                continue
            elif user_input.lower() == 'new':
                # 断开并重新连接以获得新会话
                await self.client.disconnect()
                await self.client.connect()
                self.turn_count = 0
                print("启动新对话会话（之前的上下文已清除）")
                continue

            # 发送消息 - Claude 记住此会话中的所有先前消息
            await self.client.query(user_input)
            self.turn_count += 1

            # 处理响应
            print(f"[轮次 {self.turn_count}] Claude: ", end="")
            async for message in self.client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            print(block.text, end="")
            print()  # 响应后的新行

        await self.client.disconnect()
        print(f"对话在 {self.turn_count} 轮后结束。")

async def main():
    options = ClaudeAgentOptions(
        allowed_tools=["Read", "Write", "Bash"],
        permission_mode="acceptEdits"
    )
    session = ConversationSession(options)
    await session.start()

# 示例对话：
# 轮次 1 - 你: 创建一个名为 hello.py 的文件
# 轮次 1 - Claude: 我将为你创建一个 hello.py 文件...
# 轮次 2 - 你: 那个文件里有什么？
# 轮次 2 - Claude: 我刚创建的 hello.py 文件包含...（记得！）
# 轮次 3 - 你: 为它添加一个主函数
# 轮次 3 - Claude: 我将为 hello.py 添加一个主函数...（知道是哪个文件！）

asyncio.run(main())
```

---

## 使用钩子修改行为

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

---

## 实时进度监控

```python
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    AssistantMessage,
    ToolUseBlock,
    ToolResultBlock,
    TextBlock
)
import asyncio

async def monitor_progress():
    options = ClaudeAgentOptions(
        allowed_tools=["Write", "Bash"],
        permission_mode="acceptEdits"
    )

    async with ClaudeSDKClient(options=options) as client:
        await client.query(
            "创建 5 个带有不同排序算法的 Python 文件"
        )

        # 实时监控进度
        files_created = []
        async for message in client.receive_messages():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, ToolUseBlock):
                        if block.name == "Write":
                            file_path = block.input.get("file_path", "")
                            print(f"🔨 创建中: {file_path}")
                            files_created.append(file_path)
                    elif isinstance(block, ToolResultBlock):
                        print(f"✅ 完成工具执行")
                    elif isinstance(block, TextBlock):
                        print(f"💭 Claude 说: {block.text[:100]}...")

            # 检查是否收到最终结果
            if hasattr(message, 'subtype') and message.subtype in ['success', 'error']:
                print(f"\n🎯 任务完成！")
                break

asyncio.run(monitor_progress())
```

---

## 基本文件操作（使用 query）

```python
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ToolUseBlock
import asyncio

async def create_project():
    options = ClaudeAgentOptions(
        allowed_tools=["Read", "Write", "Bash"],
        permission_mode='acceptEdits',
        cwd="/home/user/project"
    )

    async for message in query(
        prompt="创建一个带有 setup.py 的 Python 项目结构",
        options=options
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"使用工具: {block.name}")

asyncio.run(create_project())
```

---

## 错误处理

```python
from claude_agent_sdk import (
    query,
    CLINotFoundError,
    ProcessError,
    CLIJSONDecodeError
)

try:
    async for message in query(prompt="你好"):
        print(message)
except CLINotFoundError:
    print("请安装 Claude Code: npm install -g @anthropic-ai/claude-code")
except ProcessError as e:
    print(f"进程失败，退出代码: {e.exit_code}")
except CLIJSONDecodeError as e:
    print(f"解析响应失败: {e}")
```

---

## 流模式与客户端

```python
from claude_agent_sdk import ClaudeSDKClient
import asyncio

async def interactive_session():
    async with ClaudeSDKClient() as client:
        # 发送初始消息
        await client.query("今天天气怎么样？")

        # 处理响应
        async for msg in client.receive_response():
            print(msg)

        # 发送追问
        await client.query("多告诉我一些")

        # 处理追问响应
        async for msg in client.receive_response():
            print(msg)

asyncio.run(interactive_session())
```

---

## 使用自定义工具

```python
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    tool,
    create_sdk_mcp_server,
    AssistantMessage,
    TextBlock
)
import asyncio
from typing import Any

# 使用 @tool 装饰器定义自定义工具
@tool("calculate", "执行数学计算", {"expression": str})
async def calculate(args: dict[str, Any]) -> dict[str, Any]:
    try:
        result = eval(args["expression"], {"__builtins__": {}})
        return {
            "content": [{
                "type": "text",
                "text": f"结果: {result}"
            }]
        }
    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"错误: {str(e)}"
            }],
            "is_error": True
        }

@tool("get_time", "获取当前时间", {})
async def get_time(args: dict[str, Any]) -> dict[str, Any]:
    from datetime import datetime
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "content": [{
            "type": "text",
            "text": f"当前时间: {current_time}"
        }]
    }

async def main():
    # 使用自定义工具创建 SDK MCP 服务器
    my_server = create_sdk_mcp_server(
        name="utilities",
        version="1.0.0",
        tools=[calculate, get_time]
    )

    # 配置带有服务器的选项
    options = ClaudeAgentOptions(
        mcp_servers={"utils": my_server},
        allowed_tools=[
            "mcp__utils__calculate",
            "mcp__utils__get_time"
        ]
    )

    # 使用 ClaudeSDKClient 进行交互式工具使用
    async with ClaudeSDKClient(options=options) as client:
        await client.query("123 * 456 是多少？")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"计算: {block.text}")

        # 跟进时间查询
        await client.query("现在几点？")

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(f"时间: {block.text}")

asyncio.run(main())
```

---

## 结构化输出

```python
from claude_agent_sdk import query, ClaudeAgentOptions
import json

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

async def extract_structured_data():
    async for message in query(
        prompt="分析此文档并提取关键信息",
        options=ClaudeAgentOptions(
            output_format={"type": "json_schema", "schema": schema}
        )
    ):
        if hasattr(message, 'structured_output') and message.structured_output:
            data = message.structured_output
            print(f"标题: {data['title']}")
            print(f"标签: {data['tags']}")
            print(f"优先级: {data['priority']}")

asyncio.run(extract_structured_data())
```

---

## 子代理使用

```python
from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition

# 定义前端专家子代理
frontend_expert = AgentDefinition(
    description="专门处理前端开发任务",
    prompt="你是 React 和 TypeScript 专家。",
    tools=["Read", "Write", "Glob"],
    model="haiku"
)

# 定义后端专家子代理
backend_expert = AgentDefinition(
    description="专门处理后端 API 开发",
    prompt="你是 Python FastAPI 和数据库专家。",
    tools=["Read", "Write", "Bash"],
    model="sonnet"
)

# 使用子代理
options = ClaudeAgentOptions(
    agents={
        "frontend-expert": frontend_expert,
        "backend-expert": backend_expert
    }
)

async def use_subagents():
    async for message in query(
        prompt="创建一个全栈应用，包括 React 前端和 FastAPI 后端",
        options=options
    ):
        print(message)

asyncio.run(use_subagents())
```
