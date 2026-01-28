# AgentForge

> 智能体自动化部署框架 - 通过自然语言输入自动创建和部署 AI 智能体

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## 特性

- **自然语言输入**：用一句话描述需求，自动生成完整的智能体部署
- **五阶段工作流**：意图分析 → 资源检查 → 资源构建 → 验证 → 保存
- **循环学习**：成功的配置自动保存到数据库，后续优先使用
- **多框架支持**：LangChain、OpenHands
- **美化 CLI**：基于 Rich 的交互式命令行界面
- **增强日志**：完整记录执行过程，支持深度调试
- **MCP 集成**：使用 Model Context Protocol 扩展能力
- **修复记录**：自动记录验证阶段的修复过程，持续优化

## 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/SuperLS007/AgentForge.git
cd AgentForge

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 配置

复制 `.env.example` 到 `.env` 并配置 API 密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# AgentForge 框架 API 配置
ANTHROPIC_BASE_URL=https://open.bigmodel.cn/api/anthropic
ANTHROPIC_API_KEY=your_api_key_here

# 模型配置
AGENTFORGE_MODEL=glm-4.7
```

### 使用

启动交互式 CLI：

```bash
python -m agentforge.cli
```

#### 主菜单功能

| 命令 | 说明 |
|------|------|
| `create` / `1` | 创建新的智能体 |
| `list` / `2` | 查看资源数据库 |
| `purge` / `3` | 清除资源库 |
| `exit` / `0` | 退出程序 |

#### Create - 创建智能体

选择 `create` 后，输入自然语言描述您的需求：

```
请输入需求描述: 创建一个 Redis 智能体，能存储和获取键值数据
```

然后选择验证模式：
- `auto` - 自动验证（推荐）
- `manual` - 手动验证

#### List - 查看资源库

三级菜单系统，支持：
1. **统计汇总**：显示各类资源数量
2. **分类查看**：分别查看信源、智能体、管理工具的详细信息
3. **详情展示**：查看单个资源的完整配置和修复记录
4. **列表视图**：查看全部资源的简洁列表

#### Purge - 清除资源库

多级菜单系统，支持：
1. 选择资源类型
2. 查看该类型下的所有资源
3. 选择具体资源删除或全部删除
4. 每级菜单都可以返回上一级

## 部署生成的智能体

生成的智能体部署文件位于 `data/output/wf_<timestamp>_<id>/` 目录。

**每个生成的项目都自带 `DEPLOYMENT.md` 部署指导文件**，包含该项目的：
- 服务列表和端口配置
- 快速启动命令
- 智能体 API 使用示例
- 管理工具访问地址
- 故障排查指南

### 快速部署步骤

```bash
# 1. 进入输出目录
cd data/output/wf_<timestamp>_<id>

# 2. 配置环境变量
export API_BASE=https://openrouter.ai/api/v1
export API_KEY=your-key-here
export MODEL_NAME=meta-llama/llama-3.1-70b-instruct

# 3. 启动服务
docker compose up -d

# 4. 测试智能体
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"payload": "你好"}'

# 5. 停止服务
docker compose down -v
```

## 架构

### 五阶段工作流

```
用户输入自然语言
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. Intent Analysis (意图分析)                               │
│    - 判断是否与创建智能体相关                                │
│    - 提取关键信息（类型、信源、框架）                        │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Resource Check (资源检查)                                │
│    - 查询数据库中的历史配置                                  │
│    - 网络搜索最佳实践（如需要）                              │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Resource Build (资源构建)                                │
│    - 生成 docker-compose.yml                                │
│    - 生成 Dockerfile                                        │
│    - 生成智能体代码                                          │
│    - 生成管理工具配置（每个信源必须有对应管理工具）           │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Validation (验证)                                        │
│    - 启动容器                                                │
│    - 执行测试                                                │
│    - 自动修复（最多重试 3 次）                               │
│    - 记录修复过程到数据库                                    │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Save Library (保存到资源库)                              │
│    - 保存信源配置到数据库                                    │
│    - 保存智能体配置到数据库                                  │
│    - 保存管理工具配置到数据库（必须）                         │
│    - 保存验证阶段的修复记录                                  │
│    - 更新成功计数                                            │
└─────────────────────────────────────────────────────────────┘
```

### 目录结构

```
AgentForge/
├── agentforge/                 # 核心模块
│   ├── __init__.py            # 配置管理 (Config 类)
│   ├── cli.py                 # 交互式 CLI 入口
│   ├── core/                  # 核心模块
│   │   ├── agent.py           # AgentForgeAgent 核心类
│   │   └── __init__.py
│   ├── database/              # 数据库模块
│   │   ├── models.py          # 数据模型
│   │   └── database.py        # 数据库操作 (DatabaseFactory)
│   ├── mcp_servers/           # MCP 服务器
│   │   ├── __init__.py
│   │   ├── docker_tools.py    # Docker MCP 工具
│   │   └── database_tools.py  # Database MCP 工具
│   ├── utils/                 # 工具模块
│   │   ├── __init__.py
│   │   └── logger.py          # 日志系统 (WorkflowLogger)
│   └── workflow/              # 工作流引擎
│       ├── __init__.py
│       ├── engine.py          # 五阶段工作流 (WorkflowEngine)
│       └── prompts.py         # 系统提示词和 Schema
├── .claude/                   # Claude 配置
│   └── skills/                # Skills 定义
│       ├── intent_analysis/   # 意图分析 Skill
│       ├── resource_check/    # 资源检查 Skill
│       ├── resource_build/    # 资源构建 Skill
│       ├── validation/        # 验证 Skill
│       └── save_library/      # 保存到资源库 Skill
├── data/                      # 数据目录
│   ├── databases/             # SQLite 数据库目录
│   │   ├── sources.db         # 信源配置数据库
│   │   ├── agents.db          # 智能体配置数据库
│   │   └── admin_tools.db     # 管理工具配置数据库
│   ├── logs/                  # 工作流日志
│   │   └── wf_<timestamp>_<id>/  # 每次运行的日志
│   └── output/                # 构建输出目录
│       └── wf_<timestamp>_<id>/  # 每次构建的输出
│           ├── docker-compose.yml
│           ├── DEPLOYMENT.md  # 部署指导（自动生成）
│           └── agent/         # 智能体代码
├── docs/                      # 文档目录
├── .env.example               # 环境配置示例
├── requirements.txt           # Python 依赖
└── README.md                  # 本文件
```

## 支持的信源类型

| 类型 | 描述 | Docker 镜像示例 | 管理工具 |
|------|------|-----------------|----------|
| PostgreSQL | 关系型数据库 | `postgres:16-alpine` | pgAdmin4 |
| MySQL | 关系型数据库 | `mysql:8.0` | phpMyAdmin |
| MongoDB | 文档数据库 | `mongo:7` | Mongo Express |
| Redis | 缓存数据库 | `redis:7.2-alpine` | Redis Commander |
| Qdrant | 向量数据库 | `qdrant/qdrant:latest` | Qdrant Dashboard |
| Chroma | 向量数据库 | `chromadb/chroma:latest` | Chroma UI |
| Kafka | 消息队列 | `confluentinc/cp-kafka:latest` | Kafka UI |
| RabbitMQ | 消息队列 | `rabbitmq:management` | Management Plugin |

> **注意**：每个信源都会自动配置对应的管理工具，方便可视化管理。

## 支持的智能体框架

- **LangChain**：成熟的 LLM 应用开发框架
- **OpenHands**：AI 软件工程师框架

## 循环学习机制

AgentForge 会记录验证阶段的修复过程，包括：
- **问题描述**：遇到的具体错误
- **解决方案**：如何修复的
- **文件位置**：修复的文件路径和行号
- **代码对比**：修复前后的代码

这些修复记录会保存到资源库，下次遇到相同配置时可以参考历史解决方案。

## 资源库结构

| 资源类型 | 说明 | 示例 |
|----------|------|------|
| 信源 | 数据库、消息队列等 | Redis, PostgreSQL, MongoDB |
| 智能体 | 完整的智能体代码和配置 | LangChain Redis Agent |
| 管理工具 | Web 管理界面（每个信源必须有） | Redis Commander, pgAdmin4, Mongo Express |

### 管理工具映射表

| 信源类型 | 管理工具 | Docker 镜像 | 默认端口 |
|----------|----------|------------|----------|
| Redis | Redis Commander | `rediscommander/redis-commander:latest` | 8081 |
| PostgreSQL | pgAdmin4 | `dpage/pgadmin4:latest` | 5050 |
| MySQL | phpMyAdmin | `phpmyadmin:latest` | 8080 |
| MongoDB | Mongo Express | `mongo-express:latest` | 8081 |
| Kafka | Kafka UI | `provectuslabs/kafka-ui:latest` | 8080 |
| RabbitMQ | Management Plugin | `rabbitmq:management` | 15672 |

## 技术栈

- **Claude Agent SDK**：Anthropic 官方 SDK，用于构建智能体工作流
- **FastAPI**：智能体 API 服务框架
- **Docker & Docker Compose**：容器化部署
- **SQLite**：本地配置存储
- **Rich**：美化 CLI 界面

## 许可证

MIT License
