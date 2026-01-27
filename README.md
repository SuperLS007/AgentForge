# AgentForge

> 智能体自动化部署框架 - 通过自然语言输入自动创建和部署 AI 智能体

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## 特性

- **自然语言输入**：用一句话描述需求，自动生成完整的智能体部署
- **五阶段工作流**：意图分析 → 资源检查 → 资源构建 → 验证 → 保存
- **循环学习**：成功的配置自动保存到数据库，后续优先使用
- **多框架支持**：LangChain、OpenHands
- **完整日志**：记录所有阶段的 LLM 输入输出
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

# 生成的智能体 API 配置（可选）
API_BASE=https://openrouter.ai/api/v1
API_KEY=your_openrouter_api_key
MODEL_NAME=meta-llama/llama-3.1-70b-instruct
```

### 使用

```bash
# 创建一个 Redis 智能体
agentforge create -p "创建一个 Redis 智能体，能存储和获取键值数据"

# 创建一个 PostgreSQL 智能体（手动验证模式）
agentforge create -p "创建一个 PostgreSQL 智能体，能管理用户数据" --validation-mode manual

# 列出所有资源
agentforge list

# 查看工作流日志
agentforge logs

# 显示工作流详情
agentforge show <workflow-id>

# 清除资源库
agentforge purge --type sources -y

# 查看状态
agentforge status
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
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Validation (验证)                                        │
│    - 启动容器                                                │
│    - 执行测试                                                │
│    - 自动修复（最多重试 3 次）                               │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Save Library (保存到资源库)                              │
│    - 保存成功的配置到数据库                                  │
│    - 更新成功计数                                            │
└─────────────────────────────────────────────────────────────┘
```

### 目录结构

```
AgentForge/
├── agentforge/
│   ├── __init__.py              # 配置管理
│   ├── cli.py                   # CLI 入口
│   ├── core/                    # 核心模块
│   │   ├── agent.py             # 智能体类
│   │   └── ...
│   ├── database/                # 数据库模块
│   │   ├── models.py            # 数据模型
│   │   └── database.py          # 数据库操作
│   ├── mcp_servers/             # MCP 服务器
│   │   ├── docker_tools.py      # Docker 工具
│   │   └── database_tools.py    # 数据库工具
│   ├── utils/                   # 工具模块
│   │   └── logger.py            # 日志系统
│   ├── workflow/                # 工作流引擎
│   │   └── engine.py            # 五阶段工作流
│   └── skills/                  # Agent Skills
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
├── .env                         # 环境配置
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

## 开发

### 运行测试

```bash
# 激活虚拟环境
conda activate autoworkflow

# 运行测试脚本
python test_final.py
```

### 添加新的 MCP 工具

在 `agentforge/mcp_servers/` 中创建新工具：

```python
from claude_agent_sdk import tool, create_sdk_mcp_server

@tool("tool_name", "工具描述", {"param": type})
async def my_tool(args):
    return {"content": [{"type": "text", "text": "结果"}]}

# 添加到服务器
server = create_sdk_mcp_server(
    name="my-server",
    tools=[my_tool]
)
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
