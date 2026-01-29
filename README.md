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
- **断点续传**：工作流失败后可从任意阶段恢复执行，无需从头开始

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
| `resume` / `2` | 断点续传（恢复失败的任务） |
| `list` / `3` | 查看资源数据库 |
| `purge` / `4` | 清除资源库 |
| `exit` / `0` | 退出程序 |

#### Create - 创建智能体

选择 `create` 后，输入自然语言描述您的需求：

```
请输入需求描述: 创建一个 Redis 智能体，能存储和获取键值数据
```

然后选择验证模式：
- `auto` - 自动验证（推荐）
- `manual` - 手动验证

#### Resume - 断点续传

当工作流在某个阶段失败时，可以使用断点续传功能从失败的阶段继续执行，无需从头开始：

```
请选择要恢复的任务: 1
请选择从哪个阶段继续:
  1 - 从当前失败阶段重试
  2 - 从上一个成功阶段重新开始
```

断点续传支持：
- 查看失败的工作流列表（最多显示 10 个）
- 查看每个失败任务的详细信息（工作流 ID、用户输入、失败阶段、错误信息）
- 选择从任意阶段重新开始
- 保留已完成阶段的数据，只重新执行指定阶段及之后的阶段

#### List - 查看资源库

三级菜单系统，支持：
1. **统计汇总**：显示各类资源数量
2. **分类查看**：分别查看信源、智能体、管理工具的详细信息
3. **详情展示**：查看单个资源的完整配置和修复记录
4. **列表视图**：查看全部资源的简洁列表

#### Purge - 清除资源库

多级菜单系统，支持：
1. **清除信源** - 删除历史信源配置
2. **清除智能体** - 删除历史智能体配置
3. **清除管理工具** - 删除历史管理工具配置
4. **清除工作流快照** - 删除断点续传的快照记录
5. **清除全部** - 清空所有资源数据库

每级菜单都可以返回上一级。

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
│    - 使用结构化输出返回分析结果                              │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Resource Check (资源检查)                                │
│    - 查询数据库中的历史配置（优先使用成功次数多的）          │
│    - 网络搜索最佳实践（如需要）                              │
│    - 使用外部 MCP 工具读取文档                              │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Resource Build (资源构建)                                │
│    - 搜索并了解真实用法（不盲目套用模板）                    │
│    - 生成 docker-compose.yml                                │
│    - 生成 Dockerfile 和智能体代码                           │
│    - 生成管理工具配置（每个信源必须有对应管理工具）           │
│    - 生成 DEPLOYMENT.md 部署指导文档                         │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Validation (验证)                                        │
│    - 启动容器（docker compose up -d）                        │
│    - 执行测试                                                │
│    - 多轮验证的增量学习（最多重试 3 次）                     │
│    - 记录修复过程到 FixRecord                                │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Save Library (保存到资源库)                              │
│    - 保存信源配置到数据库                                    │
│    - 保存智能体配置到数据库                                  │
│    - 保存管理工具配置到数据库（必须）                         │
│    - 保存验证阶段的修复记录（FixRecord）                     │
│    - 更新成功计数                                            │
└─────────────────────────────────────────────────────────────┘
```

### WorkflowEngine 工作原理

**WorkflowEngine** ([agentforge/workflow/engine.py](agentforge/workflow/engine.py)) 是整个框架的核心，负责协调五个阶段的执行：

1. **智能体创建**：每个阶段使用 `ClaudeSDKClient` 创建独立的智能体实例
2. **MCP 工具集成**：
   - 内置 MCP 服务器：docker（容器操作）、database（数据存储）、web-search（网络搜索）
   - 外部 MCP 服务器：通过 `.mcp.json` 配置加载（如文档读取、代码搜索）
3. **结构化输出**：使用 `output_format` 配置 JSON Schema，确保返回格式正确
4. **日志记录**：通过 Hooks 记录每个 LLM 调用和工具调用
5. **断点续传**：通过 WorkflowSnapshot 保存中间状态，支持从任意阶段恢复

### 目录结构

```
AgentForge/
├── agentforge/                 # 核心模块
│   ├── __init__.py            # 配置管理 (Config 类)
│   ├── cli.py                 # 交互式 CLI 入口
│   ├── database/              # 数据库模块
│   │   ├── models.py          # 数据模型 (Source, Agent, AdminTool, FixRecord 等)
│   │   ├── database.py        # 数据库操作 (DatabaseFactory, SourceDatabase, AgentDatabase, AdminToolDatabase)
│   │   └── workflow_db.py     # 工作流快照数据库（断点续传）
│   ├── mcp_servers/           # MCP 服务器
│   │   ├── __init__.py
│   │   ├── docker_tools.py    # Docker MCP 工具
│   │   └── database_tools.py  # Database MCP 工具
│   ├── utils/                 # 工具模块
│   │   ├── __init__.py
│   │   └── logger.py          # 日志系统 (WorkflowLogger, LLMCall, ToolCall)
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
├── .mcp.json                  # 外部 MCP 服务器配置
├── data/                      # 数据目录
│   ├── databases/             # SQLite 数据库目录
│   │   ├── sources.db         # 信源配置数据库
│   │   ├── agents.db          # 智能体配置数据库
│   │   ├── admin_tools.db     # 管理工具配置数据库
│   │   └── workflows.db       # 工作流快照数据库（断点续传）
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
| Redis | 缓存数据库 | `redis:7.2-alpine` | Redis Insight |
| Qdrant | 向量数据库 | `qdrant/qdrant:latest` | Qdrant Dashboard |
| Chroma | 向量数据库 | `chromadb/chroma:latest` | Chroma UI |
| Kafka | 消息队列 | `confluentinc/cp-kafka:latest` | Kafka UI |
| RabbitMQ | 消息队列 | `rabbitmq:management` | Management Plugin |

> **注意**：每个信源都会自动配置对应的管理工具，方便可视化管理。

## 支持的智能体框架

- **LangChain**：成熟的 LLM 应用开发框架
- **OpenHands**：AI 软件工程师框架

## 智能资源复用机制

AgentForge 引入了 **智能匹配系统**，根据数据库中历史配置与当前需求的匹配程度，采用不同的复用策略：

### 匹配类型（match_type）

| 类型 | 说明 | 策略 | 示例场景 |
|------|------|------|----------|
| `full` | 完全匹配 | 参考现有代码路径，复制/重写后生成 | 数据库中存在相同的「信源+框架」配置（如 LangChain+Redis），且 `success_count > 0` |
| `partial` | 部分匹配 | 参考部分代码，搜索缺失组件 | 存在部分可复用配置（如已有 Redis，需要 LangChain+Redis+MySQL） |
| `none` | 无匹配 | 从零开始，完整搜索构建 | 数据库中没有相关配置 |

### 代码路径追踪

每个成功保存的配置都会记录 `output_directory_path`，存储已验证代码的完整路径：

```python
# Source 数据模型
@dataclass
class Source:
    output_directory_path: Optional[str] = None  # 代码输出目录路径，用于复用时参考

# Agent 数据模型
@dataclass
class Agent:
    output_directory_path: Optional[str] = None  # 代码输出目录路径，用于复用时参考
```

### 智能保存策略

保存阶段（Save Library）采用智能合并方式，避免创建重复记录：

1. **先查询**：使用 `mcp__database__query_agents` 和 `mcp__database__query_sources` 检查记录是否存在
2. **根据情况操作**：
   - **记录已存在**：使用 `mcp__database__increment_success` 递增 `success_count`
   - **记录不存在**：使用 `mcp__database__save_source`/`mcp__database__save_agent` 保存，并传入 `output_directory_path`
   - **有新修复**：使用 `mcp__database__add_fixes` 追加修复记录

### 新增 MCP 工具

| 工具名称 | 说明 | 参数 |
|---------|------|------|
| `mcp__database__increment_success` | 递增已存在记录的成功计数 | `record_type` ("source"/"agent")、`name` |
| `mcp__database__add_fixes` | 追加新的修复记录到现有配置 | `record_type`、`name`、`fixes`（数组） |

### 复用流程示例

```
用户需求: "创建一个 LangChain + Redis 智能体"
              │
              ▼
┌─────────────────────────────────────┐
│  资源检查阶段 (Resource Check)       │
│                                     │
│ 查询数据库:                          │
│ - LangChain + Redis 存在？          │
│ - success_count > 0 ?               │
│                                     │
│ 结果: match_type = "full"           │
│ 返回: output_directory_path         │
└─────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│  资源构建阶段 (Resource Build)       │
│                                     │
│ 1. 使用 Read 工具读取历史代码        │
│ 2. 分析代码结构和配置                │
│ 3. 复制/重写代码                     │
│ 4. 根据当前需求调整                  │
│ 5. 仍生成完整部署文件                │
└─────────────────────────────────────┘
```

## 循环学习机制

AgentForge 通过 **FixRecord** 数据模型记录验证阶段的修复过程：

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

### 学习流程

1. **验证阶段**：当部署失败时，智能体会：
   - 搜索错误解决方案
   - 修复代码
   - 记录 FixRecord

2. **保存到资源库**：
   - Source.fixes_applied：信源配置的修复记录
   - Agent.fixes_applied：智能体配置的修复记录

3. **优先复用**：资源检查阶段会优先使用 `success_count` 高的配置，这些配置包含了经过验证的修复方案

### 增量学习策略

验证阶段使用多轮重试机制，每轮都会利用上一轮的经验：
- **第一轮**：全面诊断，识别所有问题
- **第二轮+**：直接应用上一轮的修复方案，避免重复相同的诊断
- 经验传递格式包含：遇到的问题、尝试的修复、修复结果、相关日志

## 资源库结构

| 资源类型 | 说明 | 示例 |
|----------|------|------|
| 信源 | 数据库、消息队列等 | Redis, PostgreSQL, MongoDB |
| 智能体 | 完整的智能体代码和配置 | LangChain Redis Agent |
| 管理工具 | Web 管理界面（每个信源必须有） | Redis Insight, pgAdmin4, Mongo Express |

### 管理工具映射表

| 信源类型 | 管理工具 | Docker 镜像 | 默认端口 |
|----------|----------|------------|----------|
| Redis | Redis Insight | `redis/redisinsight:latest` | 8001 |
| PostgreSQL | pgAdmin4 | `dpage/pgadmin4:latest` | 5050 |
| MySQL | phpMyAdmin | `phpmyadmin:latest` | 8080 |
| MongoDB | Mongo Express | `mongo-express:latest` | 8081 |
| Kafka | Kafka UI | `provectuslabs/kafka-ui:latest` | 8080 |
| RabbitMQ | Management Plugin | `rabbitmq:management` | 15672 |

## 技术栈

- **Claude Agent SDK**：Anthropic 官方 SDK，用于构建多智能体工作流
  - 使用 `ClaudeSDKClient` 创建智能体实例
  - 支持结构化输出（`output_format` with `json_schema`）
  - 集成 MCP (Model Context Protocol) 服务器扩展能力
  - 通过 Hooks 记录工具调用和 LLM 调用日志
- **FastAPI**：生成的智能体 API 服务框架
- **Docker & Docker Compose v2**：容器化部署（`docker compose` 命令格式）
- **SQLite**：本地配置存储（sources.db, agents.db, admin_tools.db, workflows.db）
- **Rich**：美化 CLI 界面

## 日志和调试

### 日志文件结构

每次运行会在 `data/logs/` 目录下创建一个独立的日志文件夹：

```
data/logs/wf_<timestamp>_<id>/
├── workflow.log        # 标准日志文件（按时间顺序）
├── workflow.jsonl      # JSON Lines 格式日志（便于程序解析）
├── workflow_full.json  # 完整工作流日志（包含所有阶段数据）
└── raw_output.txt      # 原始输出（按阶段组织，方便调试）
```

### 日志内容

- **工作流级别**：开始/结束时间、状态、用户输入
- **阶段级别**：每个阶段的输入输出、LLM 调用次数、工具调用次数
- **LLM 调用**：模型名称、输入/输出 tokens、耗时
- **工具调用**：工具名称、参数、结果、错误信息

### 查看日志

```bash
# 查看最新工作流日志
ls -lt data/logs/wf_* | head -1

# 查看完整工作流数据
cat data/logs/wf_<timestamp>_<id>/workflow_full.json | jq

# 查看按阶段组织的原始输出
cat data/logs/wf_<timestamp>_<id>/raw_output.txt
```

## 故障排查

### 常见问题

#### 结构化输出失败

**现象**：某个阶段失败，日志中显示结构化输出相关错误

**可能原因**：
1. 智能体在完成工具调用后添加了额外的文本输出
2. Schema 定义与工具返回的数据结构不匹配
3. 达到最大重试次数（SDK 默认限制）

**解决方案**：
1. 查看日志中的 `raw_output.txt` 了解智能体的完整输出
2. 检查对应的 Skill 提示词是否明确禁止额外输出
3. 使用断点续传功能，从失败的阶段重试

#### error_max_turns - 轮次限制错误

**现象**：某个阶段失败，日志中显示 `error_max_turns` 错误

**原因**：Claude Agent SDK 限制每个阶段的最大对话轮次（默认为 10），复杂任务可能需要更多轮次

**解决方案**：
1. 使用断点续传功能，从失败的阶段重试
2. 在 `agentforge/workflow/engine.py` 中增加对应阶段的 `max_turns` 参数值
3. 当前所有阶段已配置为 `max_turns=50`，基本满足大多数场景

```python
# 各阶段的 max_turns 配置（位于 engine.py）
intent_analysis:   max_turns=50   # 意图分析
resource_check:    max_turns=50   # 资源检查
resource_build:    max_turns=50   # 资源构建
validation:        max_turns=50   # 验证
save_library:      max_turns=50   # 保存到资源库
```

#### 容器启动失败

**现象**：验证阶段容器无法启动

**可能原因**：
1. 端口已被占用
2. Docker 未正确运行
3. docker-compose.yml 配置错误

**解决方案**：
```bash
# 检查 Docker 状态
docker ps

# 检查端口占用
sudo lsof -i :<端口号>

# 清理僵尸容器
docker container prune

# 重新执行验证阶段
# 使用 CLI 的 resume 功能，选择从 validation 阶段开始
```

#### 数据库锁定错误

**现象**：`sqlite3.OperationalError: database is locked`

**原因**：多个进程同时访问数据库

**解决方案**：
```bash
# 确保只有一个 agentforge 进程在运行
ps aux | grep agentforge

# 如果有残留进程，结束它
kill <进程号>
```

#### API 调用失败

**现象**：连接 API 失败或超时

**解决方案**：
1. 检查 `.env` 文件中的 API 配置是否正确
2. 确认网络连接正常
3. 验证 API 密钥是否有效
4. 如果使用第三方 API 端点，确认其服务状态

### 断点续传使用指南

当工作流失败后，可以使用断点续传功能：

```
1. 在主菜单选择 resume (或输入 2)
2. 从失败任务列表中选择要恢复的工作流
3. 选择恢复模式：
   - 从当前失败阶段重试
   - 从上一个成功阶段重新开始
4. 系统会保留已完成阶段的数据，只重新执行指定阶段及之后的阶段
```

### 配置参数说明

| 参数 | 说明 | 默认值 | 位置 |
|------|------|--------|------|
| `ANTHROPIC_BASE_URL` | AgentForge 工作流使用的 API 地址 | `https://open.bigmodel.cn/api/anthropic` | `.env` |
| `ANTHROPIC_API_KEY` | AgentForge 工作流 API 密钥 | - | `.env` |
| `AGENTFORGE_MODEL` | AgentForge 工作流使用的模型 | `glm-4.7` | `.env` |
| `API_BASE` | 生成的智能体使用的 API 地址 | `https://openrouter.ai/api/v1` | `.env` |
| `API_KEY` | 生成的智能体使用的 API 密钥 | - | `.env` |
| `MODEL_NAME` | 生成的智能体使用的模型 | `meta-llama/llama-3.1-70b-instruct` | `.env` |
| `max_turns` | 每阶段最大对话轮次 | 50 | `engine.py` |
| `MAX_VALIDATION_RETRIES` | 验证最大重试次数 | 3 | `.env` |
| `VALIDATION_TIMEOUT` | 验证超时时间（秒） | 120 | `.env` |
| `LOG_LEVEL` | 日志级别 | INFO | `.env` |
| `AGENTFORGE_CONTAINER_NETWORK` | Docker 容器网络名称 | `agentforge-network` | `.env` |

### MCP 服务器配置

AgentForge 支持通过 `.mcp.json` 文件配置外部 MCP 服务器，用于扩展框架能力：

```json
{
  "mcpServers": {
    "web-reader": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-web-reader"]
    },
    "zread": {
      "command": "npx",
      "args": ["-y", "zread-mcp-server"]
    }
  }
}
```

可用外部 MCP 工具：
- `mcp__web-reader__webReader`：读取网页内容
- `mcp__zread__search_doc`：搜索 GitHub 仓库文档
- `mcp__zread__get_repo_structure`：获取仓库结构
- `mcp__zread__read_file`：读取 GitHub 文件

## 许可证

MIT License
