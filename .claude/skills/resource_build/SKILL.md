---
name: resource-build
description: 根据资源配置生成 Dockerfile、docker-compose.yml、智能体代码和管理员工具配置
allowed-tools: ["Read", "Write", "Edit", "TodoWrite", "Glob", "Grep", "Bash", "mcp__web-search__search", "mcp__web-search-prime__webSearchPrime", "mcp__web-reader__webReader", "mcp__zread__get_repo_structure", "mcp__zread__read_file"]
model: "sonnet"
max_rounds: 12
---

# 资源构建 Skill

## 概述

根据资源配置，生成所有需要的构建文件。

**生成前先搜索了解最新用法：**
- 搜索信源的官方部署方式
- 搜索智能体框架的使用示例
- 搜索管理工具的配置方法
- 阅读官方文档获取准确信息

## 依赖版本选择通用原则

### Python 库版本管理策略

| 库类型 | 推荐版本策略 | 理由 | 示例 |
|-------|-------------|------|------|
| Web框架（FastAPI） | `>=x.y.0,<x.(y+1).0` | API稳定性，同代次内小版本兼容 | `fastapi>=0.115.0,<0.116.0` |
| LLM框架（LangChain） | `>=x.y.0` | 频繁更新，锁定主版本即可 | `langchain-core>=0.3.0` |
| 数据库客户端 | `>=x.y.0,<x.(y+1).0` | 协议兼容性考虑 | `redis>=5.0.0,<6.0.0` |
| 工具库（requests） | `>=x.y.0` | 成熟稳定 | `requests>=2.31.0` |

**注意事项**：
1. 使用 `>=` 而不是 `==`，避免依赖冲突
2. 核心依赖锁定主版本，避免破坏性更新
3. 定期检查官方文档确认最新稳定版本
4. 对于快速演进的框架（如 LangChain），允许次版本更新

### API 变化应对策略

**识别 API 变化的信号**：
- `ModuleNotFoundError` - 模块被移除或重命名
- `AttributeError: module has no attribute` - 属性/方法被废弃
- `ImportError: cannot import name` - 导入路径变化
- 官方文档中的 "deprecated"、"removed"、"migration" 关键词

**搜索关键词模板**：
| 场景 | 搜索关键词 |
|-----|-----------|
| 导入错误 | "{{库名}} {{旧导入}} new import" |
| 属性不存在 | "{{属性名}} deprecated alternative" |
| 版本迁移 | "{{库名}} migration v{{x}} to v{{y}}" |
| 破坏性变更 | "{{库名}} breaking changes" |

**验证方式**：
1. 阅读官方 GitHub releases notes
2. 查看官方文档的 "Migration Guide" 章节
3. 搜索 "{{库名}} changelog" 了解变更历史

## 工作流程

### 步骤 1：搜索并了解最新信息

**搜索信源部署方式**
- "{{信源名称}} docker compose official"
- "{{信源名称}} latest stable version"

**搜索框架使用方式**
- "{{框架名}} fastapi agent example"
- "{{框架名}} integration guide"

**搜索管理工具**
- "{{信源名称}} admin tool docker"
- "{{信源名称}} web interface"

**阅读官方文档**
使用 `mcp__web-reader__webReader` 获取官方文档内容。

### 步骤 2：生成 docker-compose.yml

**使用 Docker Compose v2 格式**
- 启动：`docker compose up -d`
- 停止：`docker compose down -v`

```yaml
# 示例
version: '3.8'

services:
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

  redis-insight:
    image: redis/redisinsight:latest
    ports:
      - "8001:8001"
    depends_on:
      - redis
    networks:
      - agentforge-network

  agent:
    build: ./agent
    ports:
      - "8000:8000"
    environment:
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - API_BASE=${API_BASE}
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

### 步骤 2.5：Docker 构建通用原则

**构建上下文理解**：
- Dockerfile 中的 `COPY` 路径是相对于**构建上下文**（build context），不是相对于 Dockerfile 自身
- 如果 `context: .` 且 Dockerfile 在 `agent/` 目录，则 `COPY agent/app.py .` 是正确的

**服务间依赖配置**：
```yaml
agent:
  depends_on:
    redis:
      condition: service_healthy  # 等待健康检查通过
  restart: unless-stopped

redis:
  healthcheck:
    test: ["CMD", "redis-cli", "ping"]
    interval: 5s
    timeout: 3s
    retries: 5
```

**应用层连接重试**：
- 应用代码启动时连接依赖服务**必须带重试机制**
- 不能假设服务立即可用，即使健康检查通过了
- 参考：Docker healthcheck 只检查进程存活，不检查应用就绪

### 步骤 3：生成智能体代码

**API 格式要求**

请求：
```json
{
  "api_base_url": "https://...",
  "api_key": "sk-...",
  "model": "model-name",
  "payload": "用户输入"
}
```

响应：
```json
{
  "response": "智能体的回复",
  "metadata": {
    "agent_type": "langchain",
    "tools_used": ["tool1", "tool2"]
  }
}
```

**LangChain 示例**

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

### 步骤 4：生成 requirements.txt

**版本兼容性建议**：
- 使用 `>= 版本号` 而不是 `== 精确版本`，避免依赖冲突
- 只添加核心依赖，不要引入不必要的包
- 参考官方文档的最新版本

**推荐格式**：
```
# Web 框架
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
pydantic>=2.5.0

# LangChain 核心（按需添加）
langchain-core>=0.3.0
langchain-redis>=0.1.0

# 数据库客户端（根据需要选择）
redis>=5.0.0
psycopg2-binary>=2.9.0
pymongo>=4.6.0

# OpenAI 集成
openai>=1.50.0

# 工具
httpx>=0.26.0
python-dotenv>=1.0.0
```

**可选：国内镜像加速**（如果部署环境在国内，在 Dockerfile 中添加）：
```dockerfile
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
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

## 必须生成的文件

1. docker-compose.yml
2. agent/Dockerfile
3. agent/app.py
4. agent/requirements.txt
5. DEPLOYMENT.md
