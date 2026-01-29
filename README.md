# AgentForge

> 智能体自动化部署框架 - 通过自然语言输入自动创建和部署 AI 智能体

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## 特性

- **自然语言输入**：用一句话描述需求，自动生成完整的智能体部署
- **五阶段工作流**：意图分析 → 资源检查 → 资源构建 → 验证 → 保存
- **智能匹配复用**：根据历史配置自动匹配最佳复用策略（full/partial/none）
- **代码路径追踪**：记录已验证代码的完整路径，支持直接复用
- **修复记录继承**：自动保存验证阶段的修复过程，后续优先参考
- **多框架支持**：LangChain、OpenHands（可扩展）
- **美化 CLI**：基于 Rich 的交互式命令行界面
- **增强日志**：完整记录执行过程，支持深度调试
- **MCP 集成**：使用 Model Context Protocol 扩展能力
- **断点续传**：工作流失败后可从任意阶段恢复执行

## 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/SuperLS007/AgentForge.git
cd AgentForge

# 创建虚拟环境
conda create -n autoworkflow python=3.12
conda activate autoworkflow

# 安装依赖
pip install -r requirements.txt
```

### 配置

创建 `.env` 文件并配置 API 密钥：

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

### 使用

启动交互式 CLI：

```bash
python -m agentforge.cli
```

#### 主菜单功能

| 命令 | 说明 |
|------|------|
| `create` / `1` | 创建新的智能体 |
| `resume` / `2` | 断点续传（恢复失败的任务） |
| `list` / `3` | 查看资源数据库 |
| `purge` / `4` | 清除资源库 |
| `exit` / `0` | 退出程序 |

## 支持的信源类型

| 类型 | 描述 | Docker 镜像示例 | 管理工具 |
|------|------|-----------------|----------|
| PostgreSQL | 关系型数据库 | `postgres:16-alpine` | pgAdmin4 |
| MySQL | 关系型数据库 | `mysql:8.0` | phpMyAdmin |
| MongoDB | 文档数据库 | `mongo:7` | Mongo Express |
| Redis | 缓存数据库 | `redis:7.2-alpine` | Redis Insight |
| SQLite | 嵌入式数据库 | `nouchka/sqlite3:latest` | SQLite Web Admin |
| Qdrant | 向量数据库 | `qdrant/qdrant:latest` | Qdrant Dashboard |
| Chroma | 向量数据库 | `chromadb/chroma:latest` | Chroma UI |
| Kafka | 消息队列 | `confluentinc/cp-kafka:latest` | Kafka UI |
| RabbitMQ | 消息队列 | `rabbitmq:management` | Management Plugin |
| Memcached | 内存缓存 | `memcached:latest` | - |
| REST API | HTTP API 服务 | - | - |
| GraphQL API | GraphQL API 服务 | - | - |

## 支持的智能体框架

- **LangChain**：成熟的 LLM 应用开发框架
- **OpenHands**：AI 软件工程师框架
- **自定义框架**：支持使用 OpenAI SDK 等直接构建

## 部署生成的智能体

生成的智能体部署文件位于 `data/output/wf_<timestamp>_<id>/` 目录。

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

# 5. 查看日志
docker compose logs -f

# 6. 停止服务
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
│    - 使用结构化输出返回分析结果                              │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Resource Check (资源检查)                                │
│    - 查询数据库中的历史配置                                  │
│    - 智能匹配：full/partial/none                            │
│    - 网络搜索最佳实践（如需要）                              │
│    - 返回代码路径供下一阶段复用                              │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Resource Build (资源构建)                                │
│    - full: 复用历史代码并调整                               │
│    - partial: 部分复用 + 搜索缺失组件                        │
│    - none: 从零开始搜索构建                                  │
│    - 生成 docker-compose.yml、Dockerfile、智能体代码         │
│    - 生成 DEPLOYMENT.md 部署指导文档                         │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Validation (验证)                                        │
│    - 启动容器（docker compose up -d）                        │
│    - 执行测试                                                │
│    - 多轮验证（最多3次），增量学习                           │
│    - 记录修复过程到 FixRecord                                │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Save Library (保存到资源库)                              │
│    - 智能保存：避免重复记录                                  │
│    - 保存代码路径 output_directory_path                      │
│    - 保存修复记录（FixRecord）                               │
│    - 更新成功计数                                            │
└─────────────────────────────────────────────────────────────┘
```

### 智能资源复用机制

AgentForge 根据数据库中历史配置与当前需求的匹配程度，采用不同的复用策略：

| 匹配类型 | 说明 | 策略 | 场景示例 |
|---------|------|------|----------|
| `full` | 完全匹配 | 直接复制历史代码并调整 | 存在相同的「信源+框架」配置且 success_count > 0 |
| `partial` | 部分匹配 | 参考部分代码，搜索缺失组件 | 有 Redis 但需要 LangChain+Redis+MySQL |
| `none` | 无匹配 | 从零开始，完整搜索构建 | 数据库中没有相关配置 |

### 代码路径追踪

每个成功保存的配置都会记录 `output_directory_path`，存储已验证代码的完整路径：

```python
# Source 数据模型
@dataclass
class Source:
    output_directory_path: Optional[str] = None  # 代码输出目录路径

# Agent 数据模型
@dataclass
class Agent:
    output_directory_path: Optional[str] = None  # 代码输出目录路径
```

在资源构建阶段，如果有 `output_directory_path`，智能体会直接读取历史代码作为参考，大幅提升生成质量和速度。

### 修复记录继承

验证阶段的修复过程会被记录到 `FixRecord`：

```python
@dataclass
class FixRecord:
    issue: str                    # 问题描述
    solution: str                 # 解决方案
    file_path: Optional[str]      # 修改的文件路径
    line_number: Optional[int]    # 修改的行号
    original_code: Optional[str]  # 修复前的代码
    fixed_code: Optional[str]     # 修复后的代码
    timestamp: datetime            # 修复时间
```

后续创建相似智能体时，这些修复记录会被优先参考，避免重复相同的问题。

### 目录结构

```
AgentForge/
├── agentforge/                 # 核心模块
│   ├── __init__.py            # 配置管理 (Config 类)
│   ├── cli.py                 # 交互式 CLI 入口
│   ├── database/              # 数据库模块
│   │   ├── models.py          # 数据模型
│   │   ├── database.py        # 数据库操作
│   │   └── workflow_db.py     # 工作流快照数据库
│   ├── mcp_servers/           # MCP 服务器
│   │   ├── docker_tools.py    # Docker MCP 工具
│   │   └── database_tools.py  # Database MCP 工具
│   ├── utils/                 # 工具模块
│   │   └── logger.py          # 日志系统
│   └── workflow/              # 工作流引擎
│       ├── engine.py          # 五阶段工作流 (WorkflowEngine)
│       └── prompts.py         # 系统提示词和 Schema
├── .mcp.json                  # 外部 MCP 服务器配置
├── data/                      # 数据目录
│   ├── databases/             # SQLite 数据库
│   │   ├── sources.db         # 信源配置数据库
│   │   ├── agents.db          # 智能体配置数据库
│   │   ├── admin_tools.db     # 管理工具配置数据库
│   │   └── workflows.db       # 工作流快照数据库
│   ├── logs/                  # 工作流日志
│   └── output/                # 构建输出目录
├── docs/                      # Claude Agent SDK 文档
├── .env.example               # 环境配置示例
├── requirements.txt           # Python 依赖
└── README.md                  # 本文件
```

## 技术栈

- **Claude Agent SDK**：Anthropic 官方 SDK，用于构建多智能体工作流
- **FastAPI**：生成的智能体 API 服务框架
- **Docker & Docker Compose**：容器化部署
- **SQLite**：本地配置存储
- **Rich**：美化 CLI 界面

## 日志和调试

### 日志文件结构

每次运行会在 `data/logs/` 目录下创建一个独立的日志文件夹：

```
data/logs/wf_<timestamp>_<id>/
├── workflow.log        # 标准日志文件
├── workflow.jsonl      # JSON Lines 格式日志
├── workflow_full.json  # 完整工作流日志
└── raw_output.txt      # 原始输出（方便调试）
```

## 故障排查

### 常见问题

#### CLI 显示代码路径为"无"

**原因**：CLI 进程是在修复前启动的，加载的是旧代码

**解决方案**：退出 CLI 并重新启动

```bash
# 按 Ctrl+C 或输入 exit 退出 CLI
# 然后重新启动
python -m agentforge.cli
```

#### 结构化输出失败

**现象**：某个阶段失败，日志中显示结构化输出相关错误

**解决方案**：
1. 查看日志中的 `raw_output.txt` 了解智能体的完整输出
2. 使用断点续传功能，从失败的阶段重试

#### 容器启动失败

**解决方案**：
```bash
# 检查 Docker 状态
docker ps

# 检查端口占用
lsof -i :<端口号>

# 清理僵尸容器
docker container prune
```

## 配置参数说明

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

## 版本历史

### v0.1.0 (2025-01)

- 初始版本发布
- 五阶段工作流引擎
- 智能资源复用机制
- 代码路径追踪
- 修复记录继承
- 断点续传功能
- MCP 工具集成

## 许可证

MIT License

## GitHub

https://github.com/SuperLS007/AgentForge
