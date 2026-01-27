# 26. SDK 中的插件 (Plugins)

> 来源：https://platform.claude.com/docs/zh-CN/agent-sdk/plugins
>
> 通过 Agent SDK 加载自定义插件，使用命令、代理、技能和钩子来扩展 Claude Code

## 目录

1. [概述](#概述)
2. [什么是插件](#什么是插件)
3. [加载插件](#加载插件)
4. [验证插件安装](#验证插件安装)
5. [使用插件命令](#使用插件命令)
6. [插件结构参考](#插件结构参考)
7. [常见用例](#常见用例)
8. [故障排除](#故障排除)

---

## 概述

插件允许您使用可在项目间共享的自定义功能来扩展 Claude Code。通过 Agent SDK，您可以以编程方式从本地目录加载插件，以便向代理会话添加自定义斜杠命令、代理、技能、钩子和 MCP 服务器。

```
┌─────────────────────────────────────────────────────────────┐
│                      插件系统架构                             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                    Claude SDK                        │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                  插件加载系统                          │   │
│  │  plugins: [{ type: "local", path: "./my-plugin" }]  │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│         ┌────────────────┼────────────────┐               │
│         ▼                ▼                ▼               │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐            │
│  │ Commands │     │  Agents  │     │  Skills  │            │
│  │ 斜杠命令  │     │  子代理   │     │   技能    │            │
│  └──────────┘     └──────────┘     └──────────┘            │
│         │                │                │               │
│         ▼                ▼                ▼               │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐            │
│  │  Hooks   │     │ MCP Srv  │     │  Assets  │            │
│  │  钩子     │     │ MCP服务器 │     │  资源     │            │
│  └──────────┘     └──────────┘     └──────────┘            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 什么是插件？

插件是 Claude Code 扩展的包，可以包括：

| 组件 | 描述 | 示例 |
|------|------|------|
| **命令** | 自定义斜杠命令 | `/deploy`, `/review` |
| **代理** | 用于特定任务的专门子代理 | 代码审查专家、测试工程师 |
| **技能** | Claude 自主使用的模型调用功能 | PDF 处理、数据分析 |
| **钩子** | 响应工具使用和其他事件的事件处理程序 | PreToolUse, PostToolUse |
| **MCP 服务器** | 通过模型上下文协议的外部工具集成 | 数据库查询、API 调用 |

> 有关插件结构和如何创建插件的完整信息，请参阅[插件开发指南](https://platform.claude.com/docs/plugins)。

---

## 加载插件

通过在选项配置中提供本地文件系统路径来加载插件。SDK 支持从不同位置加载多个插件。

### Python SDK 加载插件

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="Hello",
    options=ClaudeAgentOptions(
        plugins=[
            {"type": "local", "path": "./my-plugin"},
            {"type": "local", "path": "/absolute/path/to/another-plugin"}
        ]
    )
):
    # 插件的命令、代理和其他功能现在可用
    pass
```

### TypeScript SDK 加载插件

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

for await (const message of query({
  prompt: "Hello",
  options: {
    plugins: [
      { type: "local", path: "./my-plugin" },
      { type: "local", path: "/absolute/path/to/another-plugin" }
    ]
  }
})) {
  // Plugin commands, agents, and other features are now available
}
```

### 路径规范

插件路径可以是：

| 类型 | 描述 | 示例 |
|------|------|------|
| **相对路径** | 相对于您当前工作目录解析 | `"./plugins/my-plugin"` |
| **绝对路径** | 完整文件系统路径 | `"/home/user/plugins/my-plugin"` |

> 路径应指向插件的根目录（包含 `.claude-plugin/plugin.json` 的目录）。

---

## 验证插件安装

当插件成功加载时，它们会出现在系统初始化消息中。

### Python 验证示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="Hello",
    options=ClaudeAgentOptions(
        plugins=[{"type": "local", "path": "./my-plugin"}]
    )
):
    if message.type == "system" and message.subtype == "init":
        # 检查加载的插件
        print("插件:", message.get("plugins", []))
        # 示例: [{"name": "my-plugin", "path": "./my-plugin"}]

        # 检查来自插件的可用命令
        print("命令:", message.get("slash_commands", []))
        # 示例: ["/help", "/compact", "my-plugin:custom-command"]
```

### TypeScript 验证示例

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

for await (const message of query({
  prompt: "Hello",
  options: {
    plugins: [{ type: "local", path: "./my-plugin" }]
  }
})) {
  if (message.type === "system" && message.subtype === "init") {
    // Check loaded plugins
    console.log("Plugins:", message.plugins);
    // Example: [{ name: "my-plugin", path: "./my-plugin" }]

    // Check available commands from plugins
    console.log("Commands:", message.slash_commands);
    // Example: ["/help", "/compact", "my-plugin:custom-command"]
  }
}
```

---

## 使用插件命令

来自插件的命令会自动使用插件名称进行命名空间处理，以避免冲突。格式为 `plugin-name:command-name`。

### Python 插件命令示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# 加载带有自定义 /greet 命令的插件
async for message in query(
    prompt="/my-plugin:greet",  # 使用带命名空间的插件命令
    options=ClaudeAgentOptions(
        plugins=[{"type": "local", "path": "./my-plugin"}]
    )
):
    # Claude 执行来自插件的自定义问候命令
    if message.type == "assistant":
        print(message.content)
```

### TypeScript 插件命令示例

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";

// Load a plugin with a custom /greet command
for await (const message of query({
  prompt: "/my-plugin:greet",  // Use plugin command with namespace
  options: {
    plugins: [{ type: "local", path: "./my-plugin" }]
  }
})) {
  // Claude executes the custom greeting command from the plugin
  if (message.type === "assistant") {
    console.log(message.content);
  }
}
```

### CLI 安装的插件

如果您通过 CLI 安装了插件（例如，`/plugin install my-plugin@marketplace`），您仍然可以通过提供其安装路径在 SDK 中使用它。检查 `~/.claude/plugins/` 以查找 CLI 安装的插件。

```python
import os
from pathlib import Path

# 使用 CLI 安装的插件
plugin_path = Path.home() / ".claude" / "plugins" / "my-plugin"

options = ClaudeAgentOptions(
    plugins=[{"type": "local", "path": str(plugin_path)}]
)
```

---

## 插件结构参考

插件目录必须包含 `.claude-plugin/plugin.json` 清单文件。它可以选择性地包括：

```
my-plugin/
├── .claude-plugin/
│   └── plugin.json          # 必需：插件清单
├── commands/                 # 自定义斜杠命令
│   └── custom-cmd.md
├── agents/                   # 自定义代理
│   └── specialist.md
├── skills/                   # Agent Skills
│   └── my-skill/
│       └── SKILL.md
├── hooks/                    # 事件处理程序
│   └── hooks.json
└── .mcp.json                # MCP 服务器定义
```

### plugin.json 清单示例

```json
{
  "name": "my-plugin",
  "version": "1.0.0",
  "description": "我的自定义插件",
  "author": "Your Name",
  "commands": ["commands/custom-cmd.md"],
  "agents": ["agents/specialist.md"],
  "skills": ["skills/my-skill"],
  "hooks": "hooks/hooks.json",
  "mcp": ".mcp.json"
}
```

---

## 常见用例

### 开发和测试

在开发期间加载插件，无需全局安装：

```python
options = ClaudeAgentOptions(
    plugins=[
        {"type": "local", "path": "./dev-plugins/my-plugin"}
    ]
)
```

### 项目特定的扩展

在您的项目存储库中包含插件以实现团队范围的一致性：

```python
options = ClaudeAgentOptions(
    plugins=[
        {"type": "local", "path": "./project-plugins/team-workflows"}
    ]
)
```

### 多个插件源

组合来自不同位置的插件：

```python
from pathlib import Path

options = ClaudeAgentOptions(
    plugins=[
        {"type": "local", "path": "./local-plugin"},
        {
            "type": "local",
            "path": str(Path.home() / ".claude" / "custom-plugins" / "shared-plugin")
        }
    ]
)
```

---

## 完整示例

### Python 完整示例

```python
from claude_agent_sdk import query, ClaudeAgentOptions
from pathlib import Path

async def run_with_plugin():
    plugin_path = Path(__file__).parent / "plugins" / "my-plugin"

    print(f"从以下位置加载插件: {plugin_path}")

    async for message in query(
        prompt="你有哪些可用的自定义命令？",
        options=ClaudeAgentOptions(
            plugins=[
                {"type": "local", "path": str(plugin_path)}
            ],
            max_turns=3
        )
    ):
        if message.type == "system" and message.subtype == "init":
            print(f"已加载的插件: {message.get('plugins', [])}")
            print(f"可用命令: {message.get('slash_commands', [])}")

        if message.type == "assistant":
            print(f"助手: {message.content}")

import asyncio
asyncio.run(run_with_plugin())
```

### TypeScript 完整示例

```typescript
import { query } from "@anthropic-ai/claude-agent-sdk";
import * as path from "path";

async function runWithPlugin() {
  const pluginPath = path.join(__dirname, "plugins", "my-plugin");

  console.log("Loading plugin from:", pluginPath);

  for await (const message of query({
    prompt: "What custom commands do you have available?",
    options: {
      plugins: [
        { type: "local", path: pluginPath }
      ],
      maxTurns: 3
    }
  })) {
    if (message.type === "system" && message.subtype === "init") {
      console.log("Loaded plugins:", message.plugins);
      console.log("Available commands:", message.slash_commands);
    }

    if (message.type === "assistant") {
      console.log("Assistant:", message.content);
    }
  }
}

runWithPlugin().catch(console.error);
```

---

## 故障排除

### 插件未加载

如果您的插件未出现在初始化消息中：

1. **检查路径**：确保路径指向插件根目录（包含 `.claude-plugin/`）
2. **验证 plugin.json**：确保您的清单文件具有有效的 JSON 语法
3. **检查文件权限**：确保插件目录可读

```python
# 调试：检查插件目录
from pathlib import Path

plugin_path = Path("./my-plugin")
print(f"插件目录存在: {plugin_path.exists()}")
print(f"包含 .claude-plugin: {(plugin_path / '.claude-plugin').exists()}")
print(f"包含 plugin.json: {(plugin_path / '.claude-plugin' / 'plugin.json').exists()}")
```

### 命令不可用

如果插件命令不起作用：

1. **使用命名空间**：插件命令需要 `plugin-name:command-name` 格式
2. **检查初始化消息**：验证命令是否以正确的命名空间出现在 `slash_commands` 中
3. **验证命令文件**：确保命令 markdown 文件位于 `commands/` 目录中

```python
# 正确：使用命名空间
prompt = "/my-plugin:greet"  # ✅

# 错误：没有命名空间
prompt = "/greet"  # ❌
```

### 路径解析问题

如果相对路径不起作用：

1. **检查工作目录**：相对路径从您当前的工作目录解析
2. **使用绝对路径**：为了可靠性，请考虑使用绝对路径
3. **规范化路径**：使用路径实用程序正确构造路径

```python
from pathlib import Path

# 使用绝对路径更可靠
plugin_path = Path("./my-plugin").resolve().absolute()

print(f"绝对路径: {plugin_path}")
```

---

## 另请参阅

- [插件 - 完整的插件开发指南](https://platform.claude.com/docs/plugins)
- [插件参考 - 技术规范](https://platform.claude.com/docs/plugins/reference)
- [斜杠命令](../22-slash-commands/README.md) - 在 SDK 中使用斜杠命令
- [子代理](../21-subagents/README.md) - 使用专门的代理
- [技能](../23-skills/README.md) - 使用 Agent Skills
- [MCP](../19-mcp/README.md) - 模型上下文协议

---

**最后更新**: 2026-01-27
