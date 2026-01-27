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
- **MCP 集成**：使用 Model Context Protocol 扩展能力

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

显示所有已保存的资源：
- 📦 信源（Sources）
- 🤖 智能体（Agents）
- 🔧 管理工具（Admin Tools）

#### Purge - 清除资源库

多级菜单系统，支持：
1. 选择资源类型
2. 查看该类型下的所有资源
3. 选择具体资源删除或全部删除
4. 每级菜单都可以返回上一级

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
│    - 保存成功的配置到数据库                                  │
│    - 保存验证阶段的修复记录                                  │
│    - 更新成功计数                                            │
└─────────────────────────────────────────────────────────────┘
```

### 目录结构

```
AgentForge/
├── agentforge/
│   ├── __init__.py              # 配置管理
│   ├── cli.py                   # 交互式 CLI 入口
│   ├── core/                    # 核心模块
│   │   ├── agent.py             # 智能体类
│   │   └── __init__.py
│   ├── database/                # 数据库模块
│   │   ├── models.py            # 数据模型
│   │   └── database.py          # 数据库操作
│   ├── mcp_servers/             # MCP 服务器
│   │   ├── docker_tools.py      # Docker 工具
│   │   ├── database_tools.py    # 数据库工具
│   │   └── __init__.py
│   ├── utils/                   # 工具模块
│   │   ├── logger.py            # 日志系统
│   │   └── __init__.py
│   └── workflow/                # 工作流引擎
│       ├── engine.py            # 五阶段工作流
│       ├── prompts.py
│       └── __init__.py
├── .claude/skills/              # Skills 定义
│   ├── intent_analysis/
│   ├── resource_check/
│   ├── resource_build/
│   ├── validation/
│   └── save_library/
├── data/                        # 数据目录
│   ├── databases/               # SQLite 数据库
│   ├── logs/                    # 工作流日志
│   └── output/                  # 构建输出
├── .env.example                 # 环境配置
├── requirements.txt             # Python 依赖
└── README.md                    # 本文件
```

## 支持的信源类型

| 类型 | 描述 | Docker 镜像示例 |
|------|------|-----------------|
| PostgreSQL | 关系型数据库 | `postgres:16-alpine` |
| MySQL | 关系型数据库 | `mysql:8.0` |
| MongoDB | 文档数据库 | `mongo:7` |
| Redis | 缓存数据库 | `redis:7.2-alpine` |
| Qdrant | 向量数据库 | `qdrant/qdrant:latest` |
| Chroma | 向量数据库 | `chromadb/chroma:latest` |
| Kafka | 消息队列 | `confluentinc/cp-kafka:latest` |
| RabbitMQ | 消息队列 | `rabbitmq:management` |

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
| 管理工具 | Web 管理界面 | Redis Insight, pgAdmin4 |

## 许可证

MIT License
