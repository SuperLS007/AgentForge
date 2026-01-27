# AgentForge 项目记忆

**最重要的是你需要记住永远用中文回复我，回复我都要用“老公”称呼我，你永远需在深刻了解Claude Agent SDK怎么用的前提下回答我问题、执行我的任务**

## 项目概述

**项目名称**: AgentForge
**项目描述**: 智能体自动化部署框架 - 通过自然语言输入自动创建和部署 AI 智能体
**GitHub**: https://github.com/SuperLS007/AgentForge
**主分支**: master
**虚拟环境**: autoworkflow (conda)

---

## 核心技术栈

### Claude Agent SDK
.
├── docs
   └── python-sdk
       ├── 01-getting-started
       │   └── README.md
       ├── 02-core-functions
       │   └── README.md
       ├── 03-classes
       │   └── README.md
       ├── 04-types
       │   └── README.md
       ├── 05-messages
       │   └── README.md
       ├── 06-hooks
       │   └── README.md
       ├── 07-tools
       │   └── README.md
       ├── 08-sandbox
       │   └── README.md
       ├── 09-advanced
       │   └── README.md
       ├── 10-errors
       │   └── README.md
       ├── 11-streaming-input
       │   └── README.md
       ├── 12-permissions
       │   └── README.md
       ├── 13-sessions
       │   └── README.md
       ├── 14-file-checkpointing
       │   └── README.md
       ├── 15-structured-outputs
       │   └── README.md
       ├── 16-hosting
       │   └── README.md
       ├── 17-secure-deployment
       │   └── README.md
       ├── 18-system-prompts
       │   └── README.md
       ├── 19-mcp
       │   └── README.md
       ├── 20-custom-tools
       │   └── README.md
       ├── 21-subagents
       │   └── README.md
       ├── 22-slash-commands
       │   └── README.md
       ├── 23-skills
       │   └── README.md
       ├── 24-cost-tracking
       │   └── README.md
       ├── 25-todo-tracking
       │   └── README.md
       ├── 26-plugins
       │   └── README.md
       └── README.md
### Claude Agent Skills
### MCP
### Docker 技术栈
- Dockerfile
- Docker Compose

### 环境变量配置
```bash
# .env 中的配置信息

# Claude Agent SDK 所使用的第三方API
ANTHROPIC_BASE_URL=https://open.bigmodel.cn/api/anthropic
ANTHROPIC_API_KEY=34532c09adc945cb8ebaaeff50ceadc9.DFNnErEm7i0eW1MJ
AgentForge_MODEL=glm-4.7

# 基于 Claude Agent SDK 构建的 Claude Code CLI 生成的智能体的 API 配置 (OpenRouter)
API_BASE=https://openrouter.ai/api/v1
API_KEY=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
MODEL_NAME=meta-llama/llama-3.1-70b-instruct
```