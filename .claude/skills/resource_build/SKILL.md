---
name: resource-build
description: 根据资源配置生成 Dockerfile、docker-compose.yml、智能体代码和管理员工具配置
allowed-tools: ["Read", "Write", "Edit", "TodoWrite", "Glob", "Grep", "Bash", "mcp__web-search__search"]
model: "sonnet"
max_rounds: 12
---

# 资源构建 Skill

## 概述

根据阶段2准备的资源配置，生成所有需要的构建文件。

## 重要提醒

**以下示例仅供参考！** 如果信源或框架不是示例中的类型，请使用 `mcp__web-search__search` 搜索相关信息！

## 指令

### 步骤 1：创建待办事项

使用 TodoWrite 创建任务列表：
```
- 创建构建目录结构
- 生成 docker-compose.yml
- 为每个信源生成 Dockerfile
- 生成管理员工具配置
- 生成智能体 Dockerfile
- 生成智能体代码
- 生成 requirements.txt
```

### 步骤 2：创建目录结构

```
build/
├── docker-compose.yml
├── sources/
│   ├── <source_type>/
│   │   └── Dockerfile
├── admin_tools/
│   └── <tool_name>/
│       └── docker-compose.yml
└── agent/
    ├── Dockerfile
    ├── app.py
    ├── requirements.txt
    └── tools/
        └── <tool_name>.py
```

### 步骤 3：生成 docker-compose.yml

**重要**：使用新版 Docker Compose v2 命令格式（无 -）
- 启动：`docker compose up -d`
- 停止：`docker compose down -v`

```yaml
version: '3.8'

services:
  # 信源服务
  redis:
    image: redis:7.2-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    networks:
      - agentforge-network
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 3

  # 管理工具（必须）
  redis-insight:
    image: redis/redisinsight:latest
    ports:
      - "8001:8001"
    depends_on:
      - redis
    networks:
      - agentforge-network

  # 智能体服务
  agent:
    build: ./agent
    ports:
      - "8000:8000"
    environment:
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - API_BASE_URL=${API_BASE_URL}
      - API_KEY=${API_KEY}
      - MODEL_NAME=${MODEL_NAME}
    depends_on:
      redis:
        condition: service_healthy
    networks:
      - agentforge-network

volumes:
  redis-data:

networks:
  agentforge-network:
    driver: bridge
```

### 步骤 4：生成管理员工具配置（必须）

**【重要】管理工具是必须生成的，不能省略！**

**常见信源的管理工具（仅作示例）**：

| 信源类型 | 管理工具 | Docker 镜像 |
|----------|----------|------------|
| Redis | Redis Insight | `redis/redisinsight:latest` |
| PostgreSQL | pgAdmin4 | `dpage/pgadmin4:latest` |
| MySQL | phpMyAdmin | `phpmyadmin:latest` |
| MongoDB | Mongo Express | `mongo-express:latest` |
| Kafka | Kafka UI | `provectuslabs/kafka-ui:latest` |
| RabbitMQ | Management Plugin | `rabbitmq:management` |

**重要**：如果信源类型不在上述列表中，使用 `mcp__zhipu-search__web_search` 搜索！

搜索关键词示例：
- "mongodb web management interface docker"
- "kafka web ui docker"
- "rabbitmq management docker"

### 步骤 5：生成智能体代码

**支持的框架：OpenHands 和 LangChain**

如果用户指定的框架不是这两个，需要搜索相关文档：
- "openhands docker deployment"
- "langchain agent fastapi docker"

#### API 格式要求

请求格式：
```json
{
  "api_base_url": "https://...",
  "api_key": "sk-...",
  "model": "model-name",
  "payload": "用户输入"
}
```

响应格式：
```json
{
  "response": "智能体的回复",
  "metadata": {
    "agent_type": "langchain|openhands",
    "tools_used": ["tool1", "tool2"]
  }
}
```

#### LangChain 示例

```python
from fastapi import FastAPI
from pydantic import BaseModel
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain.tools import Tool
from langchain_openai import ChatOpenAI

app = FastAPI()

class ChatRequest(BaseModel):
    api_base_url: str
    api_key: str
    model: str
    payload: str

class ChatResponse(BaseModel):
    response: str
    metadata: dict = {}

# 定义工具
def redis_set(input: str) -> str:
    """设置 Redis 键值"""
    # 实现
    pass

def redis_get(input: str) -> str:
    """获取 Redis 值"""
    # 实现
    pass

tools = [
    Tool(name="redis_set", func=redis_set, description="设置 Redis 键值"),
    Tool(name="redis_get", func=redis_get, description="获取 Redis 值"),
]

@app.post("/api/chat")
async def chat(request: ChatRequest):
    llm = ChatOpenAI(
        base_url=request.api_base_url,
        api_key=request.api_key,
        model=request.model
    )

    agent = create_openai_tools_agent(llm, tools)
    executor = AgentExecutor(agent=agent, tools=tools)

    result = await executor.ainvoke({"input": request.payload})
    return ChatResponse(response=result["output"])
```

### 步骤 6：生成 requirements.txt

```
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
python-dotenv==1.0.0

# LangChain (如果使用 LangChain)
langchain==0.1.0
langchain-openai==0.0.2

# OpenHands (如果使用 OpenHands)
openhands==0.0.1

# 数据库客户端（根据需要）
redis==5.0.1
psycopg2-binary==2.9.9
pymongo==4.6.1
```

## 输出格式

```json
{
  "docker_compose_path": "/path/to/docker-compose.yml",
  "sources_built": [...],
  "admin_tools_built": [...],
  "agent_built": {...}
}
```

## 注意事项

1. 使用 `docker compose`（无 -）而不是 `docker-compose`
2. 所有镜像优先使用 alpine 版本
3. 必须添加 healthcheck
4. 智能体框架只支持 OpenHands 和 LangChain
5. 如果示例不适用，必须搜索相关信息
