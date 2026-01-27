# 25. 待办事项列表 (Todo Tracking)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/todo-tracking
>
> 使用 Claude Agent SDK 跟踪和显示待办事项，实现有组织的任务管理

## 目录

1. [概述](#概述)
2. [待办事项生命周期](#待办事项生命周期)
3. [何时使用待办事项](#何时使用待办事项)
4. [监控待办事项变化](#监控待办事项变化)
5. [实时进度显示](#实时进度显示)

---

## 概述

待办事项跟踪提供了一种结构化的方式来管理任务并向用户显示进度。Claude Agent SDK 包含内置的待办事项功能，有助于组织复杂的工作流程并让用户了解任务进展情况。

---

## 待办事项生命周期

待办事项遵循可预测的生命周期：

```
┌─────────────────────────────────────────────────────────────┐
│                     待办事项生命周期                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. pending (待处理)                                         │
│      │                                                      │
│      │  当任务被识别时创建                                    │
│      ▼                                                      │
│  2. in_progress (进行中)                                     │
│      │                                                      │
│      │  当工作开始时激活                                       │
│      │  注意：同时只能有一个任务处于进行中状态                    │
│      ▼                                                      │
│  3. completed (已完成)                                       │
│      │                                                      │
│      │  当任务成功完成时                                       │
│      ▼                                                      │
│  (当组中所有任务都完成时移除)                                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 状态说明

| 状态 | 描述 | 图标 |
|------|------|------|
| `pending` | 待处理，任务已识别但尚未开始 | ❌ |
| `in_progress` | 进行中，当前正在处理此任务 | 🔧 |
| `completed` | 已完成，任务成功完成 | ✅ |

---

## 何时使用待办事项

SDK 会自动为以下情况创建待办事项：

| 场景 | 描述 | 示例 |
|------|------|------|
| **复杂的多步骤任务** | 需要 3 个或更多不同的操作 | 构建完整的应用系统 |
| **用户提供的任务列表** | 当提到多个项目时 | "创建 A、B 和 C" |
| **非平凡的操作** | 受益于进度跟踪 | 重构代码库 |
| **明确请求** | 当用户要求待办事项组织时 | "用待办事项跟踪" |

---

## 监控待办事项变化

### Python SDK 示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="优化我的 React 应用性能并使用待办事项跟踪进度",
    options=ClaudeAgentOptions(max_turns=15)
):
    # 待办事项更新会反映在消息流中
    if message.type == "tool_use" and message.name == "TodoWrite":
        todos = message.input.get("todos", [])

        print("待办事项状态更新：")
        for index, todo in enumerate(todos):
            status_map = {
                "completed": "✅",
                "in_progress": "🔧",
                "pending": "❌"
            }
            status = status_map.get(todo.get("status"), "❌")
            content = todo.get("content", "")
            print(f"{index + 1}. {status} {content}")
```

### TypeScript SDK 示例

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

for await (const message of query({
  prompt: "优化我的 React 应用性能并使用待办事项跟踪进度",
  options: { maxTurns: 15 }
})) {
  // 待办事项更新会反映在消息流中
  if (message.type === "tool_use" && message.name === "TodoWrite") {
    const todos = message.input.todos;

    console.log("待办事项状态更新：");
    todos.forEach((todo, index) => {
      const status = todo.status === "completed" ? "✅" :
                    todo.status === "in_progress" ? "🔧" : "❌";
      console.log(`${index + 1}. ${status} ${todo.content}`);
    });
  }
}
```

---

## 实时进度显示

### Python 进度跟踪器

```python
from claude_agent_sdk import query, ClaudeAgentOptions
from typing import List, Dict, Any

class TodoTracker:
    def __init__(self):
        self.todos: List[Dict[str, Any]] = []

    def display_progress(self):
        """显示当前进度"""
        if not self.todos:
            return

        completed = sum(1 for t in self.todos if t.get("status") == "completed")
        in_progress = sum(1 for t in self.todos if t.get("status") == "in_progress")
        total = len(self.todos)

        print(f"\n进度：{completed}/{total} 已完成")
        print(f"当前正在处理：{in_progress} 个任务\n")

        for index, todo in enumerate(self.todos):
            status = todo.get("status", "pending")
            icon_map = {
                "completed": "✅",
                "in_progress": "🔧",
                "pending": "❌"
            }
            icon = icon_map.get(status, "❌")

            # 进行中的任务使用 activeForm，其他使用 content
            if status == "in_progress":
                text = todo.get("activeForm", todo.get("content", ""))
            else:
                text = todo.get("content", "")

            print(f"{index + 1}. {icon} {text}")

    async def track_query(self, prompt: str):
        """执行查询并跟踪待办事项"""
        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(max_turns=20)
        ):
            if message.type == "tool_use" and message.name == "TodoWrite":
                self.todos = message.input.get("todos", [])
                self.display_progress()

# 使用方法
async def main():
    tracker = TodoTracker()
    await tracker.track_query("构建一个完整的身份验证系统并使用待办事项")

import asyncio
asyncio.run(main())
```

### TypeScript 进度跟踪器

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

class TodoTracker {
  private todos: any[] = [];

  displayProgress() {
    if (this.todos.length === 0) return;

    const completed = this.todos.filter(t => t.status === "completed").length;
    const inProgress = this.todos.filter(t => t.status === "in_progress").length;
    const total = this.todos.length;

    console.log(`\n进度：${completed}/${total} 已完成`);
    console.log(`当前正在处理：${inProgress} 个任务\n`);

    this.todos.forEach((todo, index) => {
      const icon = todo.status === "completed" ? "✅" :
                  todo.status === "in_progress" ? "🔧" : "❌";
      const text = todo.status === "in_progress" ? todo.activeForm : todo.content;
      console.log(`${index + 1}. ${icon} ${text}`);
    });
  }

  async trackQuery(prompt: string) {
    for await (const message of query({
      prompt,
      options: { maxTurns: 20 }
    })) {
      if (message.type === "tool_use" && message.name === "TodoWrite") {
        this.todos = message.input.todos;
        this.displayProgress();
      }
    }
  }
}

// 使用方法
const tracker = new TodoTracker();
await tracker.trackQuery("构建一个完整的身份验证系统并使用待办事项");
```

---

## TodoWrite 工具参数

| 参数 | 类型 | 描述 |
|------|------|------|
| `todos` | `array` | 待办事项列表 |
| `todos[].content` | `string` | 任务描述（用于显示） |
| `todos[].activeForm` | `string` | 进行中时的描述（可选） |
| `todos[].status` | `string` | 状态：`pending` / `in_progress` / `completed` |

---

## 重要规则

### 同时只有一个进行中任务

在任何时刻，只有**一个**待办事项可以处于 `in_progress` 状态：

```python
# 正确：只有任务 2 是 in_progress
todos = [
    {"content": "任务 1", "status": "completed"},
    {"content": "任务 2", "status": "in_progress"},  # 唯一进行中
    {"content": "任务 3", "status": "pending"}
]

# 错误：多个 in_progress
todos = [
    {"content": "任务 1", "status": "in_progress"},  # 错误！
    {"content": "任务 2", "status": "in_progress"},  # 错误！
    {"content": "任务 3", "status": "pending"}
]
```

### 立即标记完成

任务完成后应**立即**标记为 `completed`，不要批量更新：

```python
# 正确：逐个标记完成
async def process_task(task_id):
    # 标记为进行中
    await update_todo(task_id, "in_progress")

    # 执行任务
    result = await do_work(task_id)

    # 立即标记为完成
    await update_todo(task_id, "completed")
```

---

## 相关资源

- [Python SDK 参考](../README.md) - 完整的 Python API 文档
- [TypeScript SDK 参考](../../typescript-sdk/README.md) - TypeScript 版本
- [流式与单次模式](../11-streaming-input/README.md) - 了解输入模式
- [自定义工具](../20-custom-tools/README.md) - 创建自定义工具

---

**最后更新**: 2026-01-27
