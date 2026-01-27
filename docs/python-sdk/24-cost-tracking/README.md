# 24. 成本跟踪 (Cost Tracking)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/cost-tracking
>
> 了解并跟踪 Claude Agent SDK 中用于计费的令牌使用情况

## 概述

Claude Agent SDK 为与 Claude 的每次交互提供详细的令牌使用信息。

### 关键概念

| 概念 | 描述 |
|------|------|
| **步骤** | 应用程序与 Claude 之间的单个请求/响应对 |
| **消息** | 步骤内的单个消息（文本、工具使用、工具结果） |
| **使用情况** | 附加到助手消息的令牌消耗数据 |

---

## 使用情况报告结构

### 单个与并行工具使用

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 在对话中跟踪使用情况
async for message in query(
    prompt="分析这个代码库并运行测试",
    options=ClaudeAgentOptions(
        on_message=lambda msg: print(f"消息类型: {msg.type}")
    )
):
    if msg.type == "assistant" and hasattr(msg, 'usage'):
        print(f"令牌使用: {msg.usage}")
```

---

## 重要使用规则

### 1. 相同 ID = 相同使用情况

所有具有相同 `id` 字段的消息报告相同的使用情况：

```python
# 所有这些消息都有相同的 ID 和使用情况
messages = [
    {"type": "assistant", "id": "msg_123", "usage": {"output_tokens": 100}},
    {"type": "assistant", "id": "msg_123", "usage": {"output_tokens": 100}},
    {"type": "assistant", "id": "msg_123", "usage": {"output_tokens": 100}}
]

# 每个唯一消息 ID 只收费一次
unique_usage = messages[0]["usage"]
```

### 2. 每步骤收费一次

您应该只对每个步骤向用户收费一次，而不是对每个单独的消息收费。

### 3. 结果消息包含累积使用情况

```python
# 最终结果包括总使用情况
async for message in query(
    prompt="多步骤任务",
    options=ClaudeAgentOptions()
):
    if message.type == "result" and hasattr(message, 'usage'):
        print(f"总成本: ${message.usage.get('total_cost_usd', 0)}")
```

---

## 实现：成本跟踪系统

```python
from claude_agent_sdk import query, ClaudeAgentOptions

class CostTracker:
    def __init__(self):
        self.processed_message_ids = set()
        self.step_usages = []

    async def track_conversation(self, prompt: str):
        total_cost = 0

        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                on_message=lambda msg: self.process_message(msg)
            )
        ):
            if message.type == "result" and hasattr(message, 'usage'):
                total_cost = message.usage.get('total_cost_usd', 0)

        return {
            "step_usages": self.step_usages,
            "total_cost": total_cost
        }

    def process_message(self, message):
        # 只处理带有使用情况的助手消息
        if message.type != "assistant" or not hasattr(message, 'usage'):
            return

        # 如果已经处理过这个消息ID，则跳过
        if message.id in self.processed_message_ids:
            return

        # 标记为已处理并记录使用情况
        self.processed_message_ids.add(message.id)
        self.step_usages.append({
            "message_id": message.id,
            "usage": message.usage
        })

# 使用方法
tracker = CostTracker()
result = await tracker.track_conversation("分析并重构代码")
print(f"总成本: ${result['total_cost']:.4f}")
```

---

## 使用字段参考

每个使用对象包含：

| 字段 | 描述 |
|------|------|
| `input_tokens` | 处理的基础输入令牌 |
| `output_tokens` | 响应中生成的令牌 |
| `cache_creation_input_tokens` | 用于创建缓存条目的令牌 |
| `cache_read_input_tokens` | 从缓存读取的令牌 |
| `total_cost_usd` | 以美元为单位的总成本 |

---

## 相关资源

- [Python SDK 参考](../README.md) - 完整的 API 文档
- [托管 Agent SDK](../16-hosting/README.md) - 部署考虑

**最后更新**: 2026-01-27
