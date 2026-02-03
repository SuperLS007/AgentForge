# AgentForge

<div align="center">

**智能体自动化部署框架**

通过自然语言输入自动创建和部署 AI 智能体

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

</div>

---

## 项目简介

AgentForge 是一个基于 **Claude Agent SDK** 构建的智能体自动化部署框架。你只需要用自然语言描述需求，框架会自动完成从资源配置、代码生成、容器化部署到验证测试的全流程。

### 核心特点

- **自然语言输入** - 一句话描述需求，自动生成完整部署方案
- **五阶段工作流** - 意图分析 → 资源检查 → 资源构建 → 验证 → 保存
- **智能复用机制** - 根据历史成功配置自动匹配最佳复用策略
- **经验积累学习** - 验证过程中的修复记录会保存，避免重复踩坑
- **断点续传** - 工作流失败后可从任意阶段恢复执行
- **MCP 集成** - 通过 Model Context Protocol 扩展搜索和文档阅读能力

---

## 快速开始

### 1. 安装

```bash
# 克隆项目
git clone https://github.com/SuperLS007/AgentForge.git
cd AgentForge

# 创建虚拟环境
conda create -n agentforge python=3.12
conda activate agentforge

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置

复制 `.env.example` 为 `.env` 并填入配置：

```bash
cp .env.example .env
```

`.env` 文件配置示例：

```env
# AgentForge 框架 API 配置
ANTHROPIC_BASE_URL=https://open.bigmodel.cn/api/anthropic
ANTHROPIC_API_KEY=your_api_key_here
AGENTFORGE_MODEL=glm-4.7

# 生成的智能体 API 配置
API_BASE=https://openrouter.ai/api/v1
API_KEY=your-openrouter-key
MODEL_NAME=meta-llama/llama-3.1-70b-instruct
```

### 3. 启动

```bash
python -m agentforge.cli
```

### 4. 创建智能体

在 CLI 中选择 `create`，然后输入你的需求描述：

```
请输入需求描述:
> 创建一个使用 LangChain 框架的智能体，连接 Redis 数据库，
  能够存储和检索对话历史
```

等待工作流执行完成后，输出目录会包含完整的部署文件。

---

## CLI 功能

| 命令 | 说明 |
|------|------|
| `create` | 创建新的智能体 |
| `resume` | 断点续传（恢复失败的任务） |
| `list` | 查看资源数据库 |
| `purge` | 清除资源库 |

---

## 支持的信源类型

| 类型 | 描述 | Docker 镜像示例 | 管理工具 |
|------|------|-----------------|----------|
| PostgreSQL | 关系型数据库 | `postgres:16-alpine` | pgAdmin4 |
| MySQL | 关系型数据库 | `mysql:8.0` | phpMyAdmin |
| MongoDB | 文档数据库 | `mongo:7` | Mongo Express |
| Redis | 缓存数据库 | `redis:7.2-alpine` | Redis Insight |
| Qdrant | 向量数据库 | `qdrant/qdrant:latest` | Qdrant Dashboard |
| Chroma | 向量数据库 | `chromadb/chroma:latest` | Chroma UI |
| Kafka | 消息队列 | `confluentinc/cp-kafka:latest` | Kafka UI |
| RabbitMQ | 消息队列 | `rabbitmq:management` | Management Plugin |

---

## 支持的智能体框架

- **LangChain** - 成熟的 LLM 应用开发框架
- **AutoGen** - Microsoft 的多智能体对话框架
- **OpenHands** - AI 软件工程师框架
- **自定义** - 支持使用 OpenAI SDK 等直接构建

---

## 工作流架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                          用户输入自然语言                             │
└──────────────────────────────────────┬──────────────────────────────┘
                                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│  阶段 1: Intent Analysis (意图分析)                                  │
│  ───────────────────────────────────                               │
│  • 判断是否与创建智能体相关                                          │
│  • 提取关键信息（类型、信源、框架）                                  │
│  • 使用结构化输出返回分析结果                                        │
└──────────────────────────────────────┬──────────────────────────────┘
                                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│  阶段 2: Resource Check (资源检查)                                  │
│  ───────────────────────────────────                               │
│  • 查询数据库中的历史成功配置                                        │
│  • 智能匹配：full / partial / none                                 │
│  • 网络搜索最佳实践（如需要）                                        │
│  • 返回代码路径供下一阶段复用                                        │
└──────────────────────────────────────┬──────────────────────────────┘
                                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│  阶段 3: Resource Build (资源构建)                                  │
│  ───────────────────────────────────                               │
│  • full:    复用历史代码并调整                                      │
│  • partial: 部分复用 + 搜索缺失组件                                  │
│  • none:    从零开始搜索构建                                        │
│  • 生成 docker-compose.yml、Dockerfile、智能体代码                  │
└──────────────────────────────────────┬──────────────────────────────┘
                                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│  阶段 4: Validation (验证)                                          │
│  ───────────────────────────────────                               │
│  • 启动容器测试（docker compose up -d）                             │
│  • 执行 API 测试                                                    │
│  • 多轮验证（最多 3 次），增量修复                                   │
│  • 记录修复过程                                                     │
└──────────────────────────────────────┬──────────────────────────────┘
                                       ▼
┌─────────────────────────────────────────────────────────────────────┐
│  阶段 5: Save Library (保存到资源库)                                │
│  ───────────────────────────────────                               │
│  • 智能保存：避免重复记录                                           │
│  • 保存代码路径和修复记录                                           │
│  • 更新成功计数                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 智能资源复用机制

AgentForge 根据数据库中历史配置与当前需求的匹配程度，采用不同的复用策略：

| 匹配类型 | 说明 | 策略 |
|---------|------|------|
| `full` | 完全匹配 | 直接复制历史代码并调整 |
| `partial` | 部分匹配 | 参考部分代码，搜索缺失组件 |
| `none` | 无匹配 | 从零开始，完整搜索构建 |

### 代码路径追踪

每个成功保存的配置都会记录 `output_directory_path`，存储已验证代码的完整路径。后续创建相似智能体时，会直接读取历史代码作为参考。

### 修复记录继承

验证阶段的修复过程会被记录到 `FixRecord`，包括：
- 问题描述
- 解决方案
- 修改的文件路径
- 修复前后的代码

后续创建相似智能体时，这些修复记录会被优先参考。

---

## 部署生成的智能体

生成的文件位于 `data/output/wf_<timestamp>_<id>/` 目录。

```bash
# 进入输出目录
cd data/output/wf_<timestamp>_<id>

# 启动服务
docker compose up -d

# 测试智能体
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"payload": "你好"}'

# 查看日志
docker compose logs -f

# 停止服务
docker compose down -v
```

---

## 目录结构

```
AgentForge/
├── agentforge/                    # 核心模块
│   ├── __init__.py               # 配置管理 (Config 类)
│   ├── cli.py                    # 交互式 CLI 入口
│   ├── database/                 # 数据库模块
│   │   ├── models.py             # 数据模型
│   │   ├── database.py           # 数据库操作
│   │   └── workflow_db.py        # 工作流快照数据库
│   ├── mcp_servers/              # MCP 服务器
│   │   ├── docker_tools.py       # Docker MCP 工具
│   │   └── database.py           # Database MCP 工具
│   ├── utils/                    # 工具模块
│   │   └── logger.py             # 日志系统
│   └── workflow/                 # 工作流引擎
│       ├── engine.py             # 五阶段工作流 (WorkflowEngine)
│       └── prompts.py            # 系统提示词和 Schema
├── .mcp.json                     # 外部 MCP 服务器配置
├── data/                         # 数据目录
│   ├── databases/                # SQLite 数据库
│   ├── logs/                     # 工作流日志
│   └── output/                   # 构建输出目录
├── .env.example                  # 环境配置示例
├── requirements.txt              # Python 依赖
└── README.md                     # 本文件
```

---

## 配置参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `ANTHROPIC_BASE_URL` | AgentForge API 地址 | `https://open.bigmodel.cn/api/anthropic` |
| `ANTHROPIC_API_KEY` | AgentForge API 密钥 | - |
| `AGENTFORGE_MODEL` | AgentForge 使用的模型 | `glm-4.7` |
| `API_BASE` | 生成智能体使用的 API 地址 | `https://openrouter.ai/api/v1` |
| `API_KEY` | 生成智能体使用的 API 密钥 | - |
| `MODEL_NAME` | 生成智能体使用的模型 | `meta-llama/llama-3.1-70b-instruct` |
| `MAX_VALIDATION_RETRIES` | 验证最大重试次数 | 3 |
| `LOG_LEVEL` | 日志级别 | INFO |

---

## 技术栈

- **Claude Agent SDK** - Anthropic 官方 SDK，用于构建多智能体工作流
- **FastAPI** - 生成的智能体 API 服务框架
- **Docker & Docker Compose** - 容器化部署
- **SQLite** - 本地配置存储
- **Rich** - 美化 CLI 界面

---

## 故障排查

### CLI 显示代码路径为"无"

退出 CLI 并重新启动，因为 CLI 进程加载的是旧代码。

### 结构化输出失败

查看 `data/logs/` 目录下的日志文件，使用断点续传功能从失败的阶段重试。

### 容器启动失败

```bash
# 检查 Docker 状态
docker ps

# 清理僵尸容器
docker container prune
```

---

## 许可证

MIT License

---

## GitHub

[https://github.com/SuperLS007/AgentForge](https://github.com/SuperLS007/AgentForge)
